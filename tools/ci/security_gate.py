#!/usr/bin/env python3
"""Security gate (issue #47): baseline docs exist, SECURITY.md is real, and a
PR body carries a filled Security section with a reviews/NNNN-*.md reference.

Baseline checks always run. PR checks run only when PR_BODY is set (pull_request
events), so push runs stay green.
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


def check_body(body: str) -> list[str]:
    errors = []
    section = security_section(body)
    if section is None:
        return ["PR body has no '## Security' section (copy it from the template)"]
    for pattern, label in REQUIRED_BOXES:
        if not re.search(pattern, section, flags=re.I | re.M):
            errors.append(f"Security section: missing checked box for {label}")
    if not re.search(r"docs/security/reviews/\d{4}-[\w-]+\.md", section):
        errors.append("Security section: no docs/security/reviews/NNNN-*.md file named")
    return errors


def main() -> int:
    errors = check_baseline()
    body = os.environ.get("PR_BODY", "").strip()
    if body:
        errors += check_body(body)
    else:
        print("security-gate: baseline only (no PR_BODY)")
    if errors:
        for e in errors:
            print(f"security-gate: FAIL: {e}")
        return 1
    print("security-gate: OK (baseline docs present, SECURITY.md real"
          + (", PR security section filled" if body else "") + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
