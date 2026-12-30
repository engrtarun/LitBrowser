"""PR hygiene gate: Conventional Commit title + an issue reference in the body."""
from __future__ import annotations

import os
import re
import sys

TITLE_RE = re.compile(
    r"^(feat|fix|perf|docs|refactor|test|build|ci|chore|revert)(\([a-z0-9._-]+\))?!?: .+"
)
ISSUE_RE = re.compile(r"(closes|fixes|resolves)\s+#\d+|#\d+", re.I)
MAX_LEN = 72


def main() -> int:
    title = os.environ.get("PR_TITLE", "")
    body = os.environ.get("PR_BODY", "")
    problems = []
    if not TITLE_RE.match(title.strip()):
        problems.append(
            "title must be Conventional Commits, e.g. "
            "`fix(app): keep swapchain alive on minimize`"
        )
    if len(title.strip()) > MAX_LEN:
        problems.append(f"title longer than {MAX_LEN} chars")
    if not ISSUE_RE.search(body):
        problems.append("body must reference an issue, e.g. `Closes #12`")
    if problems:
        print("pr-hygiene FAIL:")
        for p in problems:
            print(f"  {p}")
        return 1
    print("pr-hygiene OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
