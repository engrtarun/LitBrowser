"""Forbidden-assets gate: chat exports, screenshots, large binaries, videos."""
from __future__ import annotations

import sys
from pathlib import Path

FORBIDDEN_NAMES = {
    "INDEX.md", ".sync_state.json",
}
FORBIDDEN_DIRS = {"sessions", "shots", "thumbnails"}
FORBIDDEN_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".mp4", ".mov", ".mkv",
    ".webm", ".mp3", ".wav", ".flac", ".zip", ".7z", ".rar", ".exe", ".msi",
    ".db", ".sqlite", ".jsonl",
}
ALLOWED_PREFIXES = ("tools/", "docs/", ".github/")
MAX_BYTES = 512 * 1024
HARDCODED_ALLOW = {
    "tools/deps/webview2/webview2.zip",  # pinned dependency, review manually
}


def main() -> int:
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    bad = []
    for n in names:
        rel = n.replace("\\", "/")
        if rel in HARDCODED_ALLOW:
            continue
        if rel.startswith(ALLOWED_PREFIXES):
            continue
        p = Path(n)
        parts = rel.split("/")
        if p.name in FORBIDDEN_NAMES or any(x in FORBIDDEN_DIRS for x in parts[:-1]):
            bad.append((rel, "private chat/asset path"))
        elif p.suffix.lower() in FORBIDDEN_EXTS:
            bad.append((rel, f"extension {p.suffix.lower()}"))
        elif p.is_file() and p.stat().st_size > MAX_BYTES:
            bad.append((rel, f"{p.stat().st_size} bytes > {MAX_BYTES}"))
    if bad:
        print("forbidden-chats-assets FAIL:")
        for rel, why in bad:
            print(f"  {rel} ({why})")
        return 1
    print(f"forbidden-chats-assets OK ({len(names)} files checked)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
