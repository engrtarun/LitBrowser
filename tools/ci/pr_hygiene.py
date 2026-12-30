"""PR hygiene gate: Conventional Commit title + an issue reference in the body.

Dependabot (issue #75): the exact `dependabot[bot]` login is exempt from the
body issue reference (Dependabot cannot add one). Its title must match
`ci(deps): ...` (from dependabot.yml commit-message prefix `ci` + scope) and
stay within the 72 char limit.
"""
from __future__ import annotations

import os
import re

TITLE_RE = re.compile(
    r"^(feat|fix|perf|docs|refactor|test|build|ci|chore|revert)(\([a-z0-9._-]+\))?!?: .+"
)
ISSUE_RE = re.compile(r"(closes|fixes|resolves)\s+#\d+|#\d+", re.I)
DEPENDABOT_TITLE_RE = re.compile(r"^ci\(deps\): .+")
DEPENDABOT_LOGIN = "dependabot[bot]"
MAX_LEN = 72


def evaluate(title: str, body: str, author: str = "") -> list[str]:
    title = (title or "").strip()
    bot = (author or "").strip().lower() == DEPENDABOT_LOGIN
    problems = []
    if bot:
        if not DEPENDABOT_TITLE_RE.match(title):
            problems.append("dependabot PR title must look like `ci(deps): Bump ...`")
    elif not TITLE_RE.match(title):
        problems.append(
            "title must be Conventional Commits, e.g. "
            "`fix(app): keep swapchain alive on minimize`"
        )
    if len(title) > MAX_LEN:
        problems.append(f"title longer than {MAX_LEN} chars")
    if not bot and not ISSUE_RE.search(body or ""):
        problems.append("body must reference an issue, e.g. `Closes #12`")
    return problems


def main() -> int:
    title = os.environ.get("PR_TITLE", "")
    body = os.environ.get("PR_BODY", "")
    author = os.environ.get("PR_AUTHOR", "")
    problems = evaluate(title, body, author)
    if problems:
        print("pr-hygiene FAIL:")
        for p in problems:
            print(f"  {p}")
        return 1
    print("pr-hygiene OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
