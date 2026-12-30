#!/usr/bin/env python3
"""Security gate (issue #47): baseline docs exist, SECURITY.md is real, and a
PR body carries a filled Security section whose named review file exists and
has no open Critical/High finding.

Baseline checks always run. PR checks run only when PR_BODY is set (pull_request
events), so push runs stay green. An empty PR_BODY on a pull_request event fails.

Dependabot (issue #75): the exact `dependabot[bot]` login is not given a blanket
bypass. It skips only the human review-file requirement, and in exchange must
change only `.github/workflows/*.yml` or `.github/dependabot.yml`, with every
external `uses:` ref pinned to a full 40-char commit SHA.
"""
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]

BASELINE_FILES = [
    "SECURITY.md",
    "docs/security/README.md",
    "docs/security/security-checklist.md",
    "docs/security/threat-model.md",
    "docs/security/change-review-template.md",
    "docs/security/reviews/README.md",
    "docs/security/reviews/0001-initial-security-baseline.md",
    "docs/security/references/README.md",
    "docs/security/references/pre-launch-security-audit-v2.0.pdf",
]

PLACEHOLDER_MARKS = ["5.1.x", "5.0.x", "4.0.x", "Tell them where to go"]

# At least one checked box must exist for each pattern, inside the Security section.
REQUIRED_BOXES = [
    (r"- \[x\].*security-checklist\.md", "checklist read"),
    (r"- \[x\].*docs/security/reviews/\d{4}-[\w-]+\.md", "reviews/NNNN-*.md filled"),
    (r"- \[x\].*No open Critical/High", "no open Critical/High"),
    (r"- \[x\].*(adds no storage|threat-model\.md.*updated)", "storage/server surface attested"),
]


def check_baseline() -> list[str]:
    errors = []
    for rel in BASELINE_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"missing baseline file: {rel}")
    policy = ROOT / "SECURITY.md"
    if policy.is_file():
        text = policy.read_text(encoding="utf-8")
        if "0.0.x" not in text:
            errors.append("SECURITY.md does not name supported version 0.0.x")
        for mark in PLACEHOLDER_MARKS:
            if mark in text:
                errors.append(f"SECURITY.md still contains placeholder text: {mark!r}")
    return errors


def security_section(body: str) -> str | None:
    # `\Z` must not be gated behind `^`: real PR bodies end without a newline.
    m = re.search(r"^## Security[ \t]*\r?\n(.*?)(?=^## |\Z)", body, flags=re.M | re.S)
    return m.group(1) if m else None


REVIEW_PATH_RE = re.compile(r"docs/security/reviews/\d{4}-[\w-]+\.md")
RESOLVED_RE = re.compile(r"^\s*(resolved|closed|fixed|done)\b", flags=re.I)
BLOCKING_SEVERITIES = {"critical", "high"}


def open_blocking_findings(review_text: str) -> list[str]:
    """Rows in the `## Findings` table whose severity is Critical/High and whose
    status is not Resolved/Closed/Fixed/Done."""
    out = []
    in_findings = False
    for line in review_text.splitlines():
        if line.startswith("## "):
            in_findings = line.strip().lower() == "## findings"
            continue
        if not in_findings or not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].startswith("F-"):
            continue
        if cells[1].lower() in BLOCKING_SEVERITIES and not RESOLVED_RE.match(cells[3]):
            out.append(cells[0])
    return out


def check_review(review_path: str) -> list[str]:
    path = ROOT / review_path
    if not path.is_file():
        return [f"security review file does not exist: {review_path}"]
    text = path.read_text(encoding="utf-8")
    errors = []
    for heading in ("## Findings", "## Verdict"):
        if f"\n{heading}\n" not in f"\n{text}\n":
            errors.append(f"{review_path}: missing '{heading}' section")
    blocking = open_blocking_findings(text)
    if blocking:
        errors.append(f"{review_path}: open Critical/High finding(s): {', '.join(blocking)}")
    return errors


def check_body(body: str) -> list[str]:
    errors = []
    section = security_section(body)
    if section is None:
        return ["PR body has no '## Security' section (copy it from the template)"]
    for pattern, label in REQUIRED_BOXES:
        if not re.search(pattern, section, flags=re.I | re.M):
            errors.append(f"Security section: missing checked box for {label}")
    paths = sorted(set(REVIEW_PATH_RE.findall(section)))
    if not paths:
        errors.append("Security section: no docs/security/reviews/NNNN-*.md file named")
    for rel in paths:
        errors += check_review(rel)
    return errors


# --- Dependabot (issue #75): exact bot login, narrow scope, SHA-pinned actions ---
DEPENDABOT_LOGIN = "dependabot[bot]"
USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", flags=re.M)
PINNED_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DEPENDABOT_FILE_RE = re.compile(
    r"^(?:\.github/workflows/[\w.-]+\.ya?ml|\.github/dependabot\.yml)$"
)


def is_dependabot(author: str) -> bool:
    return (author or "").strip().lower() == DEPENDABOT_LOGIN


def unpinned_uses(workflow_text: str) -> list[str]:
    """Return `uses:` refs that are external and not pinned to a 40-char SHA."""
    bad = []
    for ref in USES_RE.findall(workflow_text):
        if ref.startswith("./") or ref.startswith("docker://"):
            continue
        name, _, version = ref.partition("@")
        if not version or not PINNED_SHA_RE.match(version):
            bad.append(ref)
    return bad


def check_dependabot_files(changed: list[str]) -> list[str]:
    if not changed:
        return ["dependabot PR: changed file list is empty (PR_FILES unset?)"]
    bad = [f for f in changed if not DEPENDABOT_FILE_RE.match(f)]
    if bad:
        return [
            "dependabot PR changes files outside .github/workflows/ and "
            f".github/dependabot.yml: {', '.join(sorted(bad))}"
        ]
    return []


def check_pinned_actions() -> list[str]:
    errors = []
    wf_dir = ROOT / ".github" / "workflows"
    for path in sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))):
        text = path.read_text(encoding="utf-8")
        for ref in unpinned_uses(text):
            errors.append(f"action not pinned to a 40-char SHA in {path.name}: {ref}")
    return errors


def main() -> int:
    errors = check_baseline()
    author = os.environ.get("PR_AUTHOR", "")
    body = os.environ.get("PR_BODY")
    checked_body = body is not None
    if checked_body and is_dependabot(author):
        files = [
            x for x in re.split(r"[\s,]+", os.environ.get("PR_FILES", "")) if x
        ]
        errors += check_dependabot_files(files)
        errors += check_pinned_actions()
        print("security-gate: dependabot[bot] PR: review file waived, checking file scope + SHA pins")
    elif checked_body:
        errors += check_body(body.strip())
    else:
        print("security-gate: baseline only (PR_BODY not set)")
    if errors:
        for e in errors:
            print(f"security-gate: FAIL: {e}")
        return 1
    print("security-gate: OK (baseline docs present, SECURITY.md real"
          + (", PR security section filled" if checked_body else "") + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
