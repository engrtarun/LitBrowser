# Security change review — 0084

- **Change:** Firefox-style toolbar with search engine picker (10 engines: Google/Bing/DuckDuckGo/Perplexity/Wikipedia/Brave/Yahoo/Amazon/Ecosia/Startpage). URL-vs-search boundary: dotted hosts and `https://`/`http://` navigate; everything else (including `file:`, `javascript:`, `data:`) is treated as search text. Engine fix: `EngineHost.set_visible` now passes the state pointer (blank WebView2 root cause), remembers requested visibility, and `refit` re-runs on show with a repaint nudge so the child WebView2 paints.
- **Author / date:** engrtarun / 2026-12-31
- **PR / commit:** #84
- **Areas touched:** 8 release/client rendering only; engine pointer passed through existing FFI; no secrets, auth, storage, network, or input-parsing change beyond classifying input as URL vs search text.
- **New external services / scripts:** none
- **Storage, downloads, agent tools, server, or external service added:** no

## Gate results

| Command | Result | Evidence |
| --- | --- | --- |
| `python tools/ci/d001_ban.py <files>` | PASS | `d001-ban OK (7 files checked)` |
| `python tools/ci/forbidden_assets.py <files>` | PASS | `forbidden-chats-assets OK (8 files checked)` |
| `python tools/ci/pr_hygiene.py` (with `PR_TITLE`/`PR_BODY`) | PASS | `pr-hygiene OK` |
| `python tools/ci/security_gate.py` | PASS | `security-gate: OK (baseline docs present, SECURITY.md real)` |
| `blood check` | PASS | local `ok: check` |
| `blood test` | PASS | local `passed=15 failed=0` |

## Checklist evidence

| ID | Status | Evidence (file:line, command, or manual test) |
| --- | --- | --- |
| SEC-5.1 | PASS | Input treated as opaque text; no scheme passes through — `file:/javascript:/data:/vbscript:/blob:/view-source:/chrome:/edge:` fall through to search (packages/browser/lib.blood normalize_url) |
| SEC-5.2 | PASS | `is_allowed_url` returns false for `data:` and unsafe schemes; only `https`/`http`/`about:` allowed (packages/browser/lib.blood) |
| SEC-5.3 | PASS | No `innerHTML`-style rendering; engine names are static literals rendered via ui text/button (packages/app/main.blood) |
| SEC-5.4 | PASS | No user-generated content stored; tabs store URLs only in memory (packages/browser/lib.blood BrowserState) |
| SEC-5.5 | PASS | Search queries URL-encoded via `encode_query` (packages/browser/engines.blood) |
| SEC-5.6 | PASS | Engine dropdown shows only built-in allowlisted engines; no remote engine list fetch |
| SEC-5.8 | PASS | `set_visible` gates on stored state pointer and toggles only the engine's own child popup (packages/engine/lib.blood) |
| SEC-6.1 | PASS | No new deps; WebView2 via Microsoft runtime DLL (documented exception D-001) |
| SEC-8.1 | PASS | `blood check` passes; release build stamps FileVersion from package version 0.3.3 |
| SEC-10.2 | PASS | No telemetry or network beyond user-initiated navigation to the selected engine |

## Findings

| ID | Severity | Finding | Status | Owner / date |
| --- | --- | --- | --- | --- |
| F-1 | Low | Address bar accepts arbitrary text; unsafe schemes are routed to search, not executed. | Accepted | engrtarun / 2026-12-31 |
| F-2 | Info | WebView2 visibility state duplicated at state+228; `refit` runs on every draw cycle (16ms timer) while visible — bounded, no leak. | Accepted | engrtarun / 2026-12-31 |

## Residual risk and follow-ups

- [ ] Tab titles/URLs from navigated pages are displayed in UI — confirm no markup injection if page title contains HTML (follow-up: issue for title sanitization)

## Verdict

- [x] Ready to merge — no open Critical/High
- [ ] Blocked — reason:
