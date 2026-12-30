"""Stale agent PR workflow: label idle PRs after 7 days, close after 14.

Exempt labels: security, pinned. Idle = days since updatedAt.
Set DRY_RUN=true to print actions without calling GitHub write APIs.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone

STALE_DAYS = 7
CLOSE_DAYS = 14
EXEMPT_LABELS = {"security", "pinned"}
MARKER = "<!-- lit-stale-agent-pr -->"
STALE_LABEL = "stale"


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def age_days(updated_at: str, now: datetime) -> float:
    return (now - parse_ts(updated_at)).total_seconds() / 86400.0


def action_for(updated_at: str, now: datetime, labels: set[str]) -> str | None:
    if labels & EXEMPT_LABELS:
        return None
    age = age_days(updated_at, now)
    if age >= CLOSE_DAYS:
        return "close"
    if age >= STALE_DAYS:
        return "stale"
    return None


def gh(*args: str) -> str:
    return subprocess.run(
        ["gh", *args], capture_output=True, text=True, check=True
    ).stdout


def has_marker(number: int) -> bool:
    out = gh("pr", "view", str(number), "--json", "comments", "--jq",
             ".[].comments[].body")
    return MARKER in out


def ensure_label() -> None:
    try:
        gh("label", "create", STALE_LABEL, "--color", "F9A825",
           "--description", "No activity for 7+ days")
    except subprocess.CalledProcessError:
        pass  # label already exists


def main() -> int:
    if "--self-test" in sys.argv:
        now = datetime(2026, 1, 15, tzinfo=timezone.utc)
        cases = [
            ("2026-01-14T00:00:00Z", set(), None),
            ("2026-01-08T00:00:00Z", set(), "stale"),
            ("2026-01-01T00:00:00Z", set(), "close"),
            ("2026-01-01T00:00:00Z", {"security"}, None),
            ("2026-01-01T00:00:00Z", {"pinned"}, None),
        ]
        for ts, labels, want in cases:
            got = action_for(ts, now, labels)
            if got != want:
                print(f"FAIL {ts} {labels}: want {want}, got {got}")
                return 1
        print("stale_prs self-test OK")
        return 0

    dry = os.environ.get("DRY_RUN", "false").lower() == "true"
    now = datetime.now(timezone.utc)
    prs = json.loads(gh(
        "pr", "list", "--state", "open", "--limit", "100",
        "--json", "number,labels,updatedAt,isDraft",
    ))
    if not dry:
        ensure_label()
    acted = 0
    for pr in prs:
        labels = {label["name"] for label in pr["labels"]}
        act = action_for(pr["updatedAt"], now, labels)
        if act is None:
            continue
        acted += 1
        number = str(pr["number"])
        age = age_days(pr["updatedAt"], now)
        if act == "stale":
            print(f"PR #{number}: stale ({age:.1f} days)")
            if dry:
                continue
            if not has_marker(int(number)):
                gh("pr", "comment", number, "--body",
                   f"{MARKER}\nThis PR has had no activity for {STALE_DAYS}+ days "
                   f"and is now labeled `{STALE_LABEL}`. It will be closed after "
                   f"{CLOSE_DAYS} days of inactivity unless labeled `security` or "
                   "`pinned`.")
            gh("pr", "edit", number, "--add-label", STALE_LABEL)
        elif act == "close":
            print(f"PR #{number}: close ({age:.1f} days idle)")
            if dry:
                continue
            gh("pr", "comment", number, "--body",
               f"{MARKER}\nClosing this PR after {CLOSE_DAYS}+ days of inactivity. "
               "Reopen or open a fresh PR if the work is still wanted.")
            gh("pr", "close", number)
    print(f"stale-agent-pr: checked {len(prs)} open PRs, acted on {acted}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
