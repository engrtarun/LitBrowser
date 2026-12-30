#!/usr/bin/env python3
"""Security gate (issue #47): baseline docs exist, SECURITY.md is real, and a
PR body carries a filled Security section whose named review file exists and
has no open Critical/High finding.

Baseline checks always run. PR checks run only when PR_BODY is set (pull_request
events), so push runs stay green. An empty PR_BODY on a pull_request event fails.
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


def main() -> int:
    errors = check_baseline()
    body = os.environ.get("PR_BODY")
    checked_body = body is not None
    if checked_body:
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
