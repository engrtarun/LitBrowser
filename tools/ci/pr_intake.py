"""PR intake gate: a closing issue reference, exactly one area label, a milestone.

Brain decision Q10: draft status is a visibility state, not a merge gate, so it
is reported but never fails this check.
"""
from __future__ import annotations

import os
import re
import sys

CLOSING_RE = re.compile(r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#\d+", re.I)
AREA_RE = re.compile(r"^area:")


def main() -> int:
    body = os.environ.get("PR_BODY", "") or ""
    labels = [x.strip() for x in os.environ.get("PR_LABELS", "").split(",") if x.strip()]
    milestone = os.environ.get("PR_MILESTONE", "").strip()
    problems = []

    if not CLOSING_RE.search(body):
        problems.append("body needs a closing reference, e.g. `Closes #12`")

    areas = [x for x in labels if AREA_RE.match(x)]
    if len(areas) != 1:
        problems.append(
            f"need exactly one `area:*` label, found {len(areas)}: {areas or 'none'}"
        )

    if not milestone:
        problems.append("PR must sit in a milestone")

    if problems:
        print("pr-intake FAIL:")
        for p in problems:
            print(f"  {p}")
        return 1
    print(f"pr-intake OK (labels={labels}, milestone={milestone})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
