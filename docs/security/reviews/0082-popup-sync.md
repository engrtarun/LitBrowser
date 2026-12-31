# Security change review — 0082

- **Change:** Keep the engine's owned WebView2 popup window synced to the host window on move, resize, maximize, and minimize.
- **Author / date:** engrtarun / 2026-12-31
- **PR / commit:** #82
- **Areas touched:** 8 release/client rendering only; touches Win32 window positioning and an out-of-context WinEvent hook (`EVENT_OBJECT_LOCATIONCHANGE`). No secrets, auth, storage, network, or input-parsing change.
- **New external services / scripts:** none
- **Storage, downloads, agent tools, server, or external service added:** no

## Gate results

| Command | Result | Evidence |
| --- | --- | --- |
| `blood check` | PASS | CI blood-check job |
| `blood test` | PASS | CI blood-test job (existing suite) |

## Findings

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| F-1 | Low | WinEvent hook callback runs on the UI thread and only reads a per-window ctx prop (`GetPropA`) and repositions the engine's own child popup; no untrusted input or allocation in the callback. | Accepted |
| F-2 | Info | Hook handle is stored at state+216 and process-lifetime; no leak growth per window. | Accepted |

## Verdict

No Critical or High findings. Safe to merge.
