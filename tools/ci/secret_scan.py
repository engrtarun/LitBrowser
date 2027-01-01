#!/usr/bin/env python3
"""Fail CI when tracked text files contain likely live secrets.

Patterns target credential formats that should never be committed (GitHub,
AWS, OpenAI-style keys, private keys, Slack tokens, literal password/secret
assignments). Placeholders containing example/your_/xxx/<...> are ignored.
Run with --self-test to verify detection logic without touching the repo.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PATTERNS = [
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("github-fine-grained", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("slack-token", re.compile(r"\bxox[abpr]-[A-Za-z0-9-]{10,}\b")),
    ("openai-style-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    (
        "literal-credential",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret|password|passwd|access[_-]?token|auth[_-]?token)\b"
            r"\s*[:=]\s*[\"'][A-Za-z0-9_./+=-]{16,}[\"']"
        ),
    ),
]

TEXT_SUFFIXES = {
    ".blood", ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".json", ".jsonc", ".yml", ".yaml",
    ".toml", ".md", ".txt", ".ps1", ".cmd", ".bat", ".sh", ".svg", ".html", ".css", ".xml", ".ini", ".cfg",
}
SKIP_PARTS = {".git", "node_modules", "target", "dist", "build", "out"}
PLACEHOLDER = re.compile(r"(?i)example|your[_-]?|replace|placeholder|xxxx|<[^>]+>|\$\{|dummy|fake")
SELF = Path(__file__).resolve()


def scan_text(text: str) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if PLACEHOLDER.search(line):
            continue
        for name, rx in PATTERNS:
            if rx.search(line):
                hits.append((name, str(line_no)))
    return hits


def tracked_files() -> list[Path]:
    out = subprocess.check_output(["git", "ls-files"], text=True)
    return [Path(p) for p in out.splitlines() if p]


def self_test() -> int:
    must_hit = [
        "ghp_" + "A" * 36,
        "AKIA" + "ABCDEFGHIJKLMNOP",
        "-----BEGIN RSA PRIVATE KEY-----",
        "password = \"AbCdEfGh12345678\"",
        "sk-" + "a" * 24,
    ]
    must_pass = [
        "password = \"your_password_here\"",
        "token: ${GITHUB_TOKEN}",
        "api_key = \"example_key_000000\"",
    ]
    for sample in must_hit:
        if not scan_text(sample):
            print(f"self-test FAIL: expected detection for {sample[:18]}...")
            return 1
    for sample in must_pass:
        if scan_text(sample):
            print(f"self-test FAIL: false positive for {sample}")
            return 1
    print("secret_scan self-test: PASS")
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    failures = 0
    for rel in tracked_files():
        path = root / rel
        if not path.is_file() or path.resolve() == SELF:
            continue
        if any(part in SKIP_PARTS for part in Path(rel).parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES or path.stat().st_size > 1_000_000:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for name, line_no in scan_text(text):
            print(f"{rel}:{line_no}: possible {name}")
            failures += 1
    if failures:
        print(f"secret_scan: FAIL ({failures} finding(s))")
        return 1
    print("secret_scan: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
