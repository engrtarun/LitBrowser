"""PR intake gate: closing issue reference, exactly one area label, a milestone.

Brain decision Q10 (issue #43). Draft status is reported but never fails this
check. Closing references are verified against the GitHub API: each one must
resolve to an open issue, not a pull request, in this repository.

Dependabot (issue #75): the exact `dependabot[bot]` login is exempt from the
closing-issue link only (Dependabot cannot add one). It must still carry
`type:ci`, exactly one `area:ci` label and a milestone.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Callable

CLOSING_RE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s*(?:"
    r"(?:(?P<repo>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+))?#(?P<num>\d+)"
    r"|https?://github\.com/(?P<url_repo>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)"
    r"/issues/(?P<url_num>\d+)"
    r")",
    re.I,
)
AREA_RE = re.compile(r"^area:")
DEPENDABOT_LOGIN = "dependabot[bot]"

IssueLookup = Callable[[int], "dict | None"]


def is_dependabot(author: str) -> bool:
    return author.strip().lower() == DEPENDABOT_LOGIN


def closing_refs(body: str) -> list[tuple[str | None, int]]:
    """Return (owner/repo or None, issue number) for closing keywords in body."""
    refs: list[tuple[str | None, int]] = []
    for match in CLOSING_RE.finditer(body or ""):
        repo = match.group("repo") or match.group("url_repo")
        num = match.group("num") or match.group("url_num")
        ref = (repo, int(num))
        if ref not in refs:
            refs.append(ref)
    return refs


def _check_closing_refs(
    body: str, repo: str, lookup: IssueLookup | None
) -> list[str]:
    refs = closing_refs(body)
    if not refs:
        return ["body needs a closing reference, e.g. `Closes #12`"]

    problems: list[str] = []
    for ref_repo, num in refs:
        label = f"{ref_repo}#{num}" if ref_repo else f"#{num}"
        if ref_repo and repo and ref_repo.lower() != repo.lower():
            problems.append(
                f"closing reference {label} points to another repo; link a same-repo issue"
            )
            continue
        if lookup is None:
            problems.append(f"cannot verify closing reference {label}: no GitHub repo/token")
            continue
        try:
            issue = lookup(num)
        except Exception as exc:  # network/API errors must fail closed
            problems.append(f"could not verify closing reference {label}: {exc}")
            continue
        if issue is None:
            problems.append(f"closing reference {label} was not found in {repo}")
        elif "pull_request" in issue:
            problems.append(f"closing reference {label} is a pull request, not an issue")
        elif issue.get("state") != "open":
            state = issue.get("state", "unknown")
            problems.append(f"closing reference {label} is {state}; link an open issue")
    return problems


def evaluate(
    body: str,
    labels: list[str],
    milestone: str,
    repo: str = "",
    draft: bool = False,
    lookup: IssueLookup | None = None,
    author: str = "",
) -> list[str]:
    """Return a list of gate problems; empty list means the PR passes intake."""
    _ = draft  # reported by main(), never a gate
    bot = is_dependabot(author)
    problems: list[str] = []
    if bot:
        if "type:ci" not in labels:
            problems.append("dependabot PR needs the `type:ci` label")
    else:
        problems += _check_closing_refs(body, repo, lookup)

    areas = [x for x in labels if AREA_RE.match(x)]
    if len(areas) != 1:
        problems.append(
            f"need exactly one `area:*` label, found {len(areas)}: {areas or 'none'}"
        )
    elif bot and areas[0] != "area:ci":
        problems.append(f"dependabot PR must use `area:ci`, found {areas}")

    if not milestone.strip():
        problems.append("PR must sit in a milestone")

    return problems


def fetch_issue(repo: str, number: int, token: str = "") -> dict | None:
    url = f"https://api.github.com/repos/{repo}/issues/{number}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "lit-pr-intake",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise RuntimeError(f"GitHub API HTTP {exc.code}") from exc


def main() -> int:
    body = os.environ.get("PR_BODY", "") or ""
    labels = [
        x.strip() for x in (os.environ.get("PR_LABELS", "") or "").split(",") if x.strip()
    ]
    milestone = (os.environ.get("PR_MILESTONE", "") or "").strip()
    draft = (os.environ.get("PR_DRAFT", "") or "").strip().lower() in {
        "true",
        "1",
        "yes",
    }
    repo = (os.environ.get("GITHUB_REPOSITORY", "") or "").strip()
    author = (os.environ.get("PR_AUTHOR", "") or "").strip()
    token = (
        os.environ.get("GITHUB_TOKEN", "") or os.environ.get("GH_TOKEN", "") or ""
    ).strip()
    lookup: IssueLookup | None = None
    if repo:
        lookup = lambda number: fetch_issue(repo, number, token)

    problems = evaluate(
        body, labels, milestone, repo=repo, draft=draft, lookup=lookup, author=author
    )

    print(f"pr-intake: draft={str(draft).lower()} (reported only, not a gate)")
    if problems:
        print("pr-intake FAIL:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    if is_dependabot(author):
        print(
            f"pr-intake OK (dependabot[bot]: closing link waived, labels={labels}, "
            f"milestone={milestone})"
        )
        return 0
    print(
        f"pr-intake OK (labels={labels}, milestone={milestone}, "
        f"closing={closing_refs(body)})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
