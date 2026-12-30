# Security change review - 0080

- **Change:** Integrate Blood WebView2 engine cdylib into app shell with popup content host (#58)
- **Author / date:** agent worker / 2026-12-31
- **PR / commit:** #80 / 690c4fe
- **Areas touched:** 4 storage, 5 input, 7 deps, 8 release, 10 privacy
- **New external services / scripts:** WebView2 Runtime (system) + build-time NuGet `WebView2Loader.dll` 1.0.4443.33
- **Storage, downloads, agent tools, server, or external service added:** yes - WebView2 user data folder and build-time loader download; `threat-model.md` and `security-checklist.md` updated in this PR

## Gate results

| Command | Result | Evidence |
| --- | --- | --- |
| `python tools/ci/d001_ban.py <files>` | PASS | `d001-ban OK (3 files checked)` on engine/app files |
| `python tools/ci/forbidden_assets.py <files>` | PASS | `forbidden-chats-assets OK (10 files checked)` |
| `python tools/ci/pr_hygiene.py` (with `PR_TITLE`/`PR_BODY`) | PASS | CI `pr-hygiene` pass on PR #80 |
| `python tools/ci/pr_intake.py` (with intake env) | PASS after labels/milestone fix | label `area:engine`, milestone M2 |
| `python tools/ci/security_gate.py` | PASS after this section + review file | CI `security-gate` |
| `blood check` | PASS | `ok: check` |
| `blood test` | PASS | `listed=0 picked=13 executed=9 passed=13 failed=0` |

## Checklist evidence

| ID | Status | Evidence (file:line, command, or manual test) |
| --- | --- | --- |
| SEC-3.3 | PASS | Engine exposes no agent tools/JS bridge; only navigation/bounds/visibility exports in `packages/engine/lib.blood` |
| SEC-4.1 | PASS | WebView2 user data folder explicitly set to `%LOCALAPPDATA%\LITBrowser\WebView2` (`packages/engine/lib.blood` user-data builder) |
| SEC-4.4 | N/A | No app-side database/session file written by shell in this PR |
| SEC-5.1 | PASS | Only URL string from shell address bar is passed to `lit_engine_navigate`; no web-to-shell messages |
| SEC-5.4 | PASS | No `file:` navigation implemented in engine v1 |
| SEC-7.1 | PASS | New binary dependency is build-time only, pinned `Microsoft.Web.WebView2` 1.0.4443.33 in `.github/workflows/release.yml` |
| SEC-8.1 | PASS | Release workflow builds `litengine.dll` from Blood source and packages with SHA256SUMS |
| SEC-10.3 | PASS | User data stored locally under `%LOCALAPPDATA%`, nothing uploaded by app code |

## Findings

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| F-1 | Medium | URL policy (`is_allowed_url`) not yet enforced inside embedded engine; address bar is only input in v1 | Open - owner worker, follow-up on #58 |

## Residual risk and follow-ups

- [ ] Per-site URL policy inside engine and hash pinning for loader download, owner worker, before agent navigation ships.

## Verdict

- [x] Ready to merge - no open Critical/High
- [ ] Blocked - reason:
