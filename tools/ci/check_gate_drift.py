#!/usr/bin/env python3
"""Fail when CI job names and the gate table in docs/ci-gates.md drift apart."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CI_YML = ROOT / ".github" / "workflows" / "ci.yml"
DOCS = ROOT / "docs" / "ci-gates.md"


def ci_jobs(text: str) -> list[str]:
    jobs: list[str] = []
    in_jobs = False
    for line in text.splitlines():
        if re.match(r"^jobs:\s*$", line):
            in_jobs = True
            continue
        if in_jobs:
            if line and not line[0].isspace():
                break
            m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
            if m:
                jobs.append(m.group(1))
    return jobs


def doc_gates(text: str) -> list[str]:
    return re.findall(r"^\|\s*`([A-Za-z0-9_-]+)`\s*\|", text, flags=re.MULTILINE)


def main() -> int:
    jobs = ci_jobs(CI_YML.read_text(encoding="utf-8"))
    gates = doc_gates(DOCS.read_text(encoding="utf-8"))
    if not jobs or not gates:
        print(f"FAIL: could not parse gates (jobs={jobs}, docs={gates})")
        return 1
    missing_in_docs = [j for j in jobs if j not in gates]
    missing_in_ci = [g for g in gates if g not in jobs]
    if missing_in_docs or missing_in_ci:
        print(f"FAIL: CI jobs not in docs/ci-gates.md: {missing_in_docs}")
        print(f"FAIL: docs/ci-gates.md gates not in ci.yml: {missing_in_ci}")
        return 1
    print(f"OK: {len(jobs)} CI gates match docs/ci-gates.md ({', '.join(jobs)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
