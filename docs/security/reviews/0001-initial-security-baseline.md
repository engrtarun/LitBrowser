# Security change review — 0001 initial security baseline

- **Change:** Baseline security rulebook for LitBrowser (issue #47): SECURITY.md, `docs/security/`, .gitignore, PR template, `security-gate` CI job.
- **Author / date:** pocot (agent) / 2026-12-31
- **PR / commit:** this PR (branch `docs/issue-47-security-rulebook`)
- **Areas touched:** 1 secrets, 3 access, 4 storage, 5 input, 6 abuse, 7 deps, 8 release, 9 cost, 10 privacy
- **New external services / scripts:** none (one CI script `tools/ci/security_gate.py`, local-only)
- **Storage, downloads, agent tools, server, or external service added:** no — this PR only writes docs, `.gitignore`, template, and a CI gate

## Gate results

| Command | Result | Evidence |
| --- | --- | --- |
| `python tools/ci/d001_ban.py <files>` | PASS | see PR checks; no source files added (docs + `.py` under `tools/` allowed) |
| `python tools/ci/forbidden_assets.py <files>` | PASS | PDF under `docs/` is exempt; no binaries added |
| `python tools/ci/pr_hygiene.py` | PASS | PR checks |
| `python tools/ci/security_gate.py` | PASS | baseline self-check on this branch |
| `blood check` / `blood test` | PASS | no `.blood` files changed; PR checks |
| `git log -p --all` secret scan | PASS | no match for `AKIA…`, `ghp_…`, `sk-…`, `-----BEGIN … PRIVATE KEY` (2026-12-31) |
| `git ls-tree -r --name-only HEAD` | PASS | 48 files at baseline, no `*.exe`, no `AUDIT.md`, no `.env` (run on `46b8faa`) |

## Evidence reference PDF

- `docs/security/references/pre-launch-security-audit-v2.0.pdf`, 1,682,146 bytes,
  sha256 `34cd93c9570a646e22f735ba12fade5acaace64959219c3a6b65b5edb52530e5`
  (byte-identical to the BlackStudy copy, GitHub contents API `size` match).

## Map A — BlackStudy SEC-* rules

Status as of `46b8faa` + this PR. Evidence = file:line in this tree.

| ID | Status | Evidence / reason |
| --- | --- | --- |
| SEC-1.1 | PASS | no key-shaped strings in `packages/`; only `GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}` in `release.yml:73` |
| SEC-1.2 | PASS | `.gitignore` now covers `.env*`, `.dev.vars`, `AUDIT.md` (this PR); history scan clean |
| SEC-1.3 | PASS | `release.yml:73` uses the Actions-provided token, no hardcoded fallback |
| SEC-1.4 | PASS | `tools/` scripts print gate names/results only; no user data logged |
| SEC-1.5 | PASS | single environment (GitHub Actions secrets); no preview/prod split exists |
| SEC-2.1–2.7 | N/A | no login, cookies, passwords or accounts in v1 (threat-model §5); rule kept in checklist §2 |
| SEC-3.1 | N/A | no user records or roles |
| SEC-3.2 | N/A | no contributions/approval flow |
| SEC-3.3 | PASS | release only via `workflow_dispatch` in `release.yml:24-31`; no debug routes in `packages/app/main.blood` |
| SEC-3.4 | N/A | no server actions |
| SEC-3.5 | PASS | no routes/listeners in tracked code (`grep` for HTTP server: none) |
| SEC-3.6 | CAN'T VERIFY | persistence not implemented; settle when state files land — tracked as F-004 |
| SEC-3.7 | N/A | no web routes |
| SEC-4.1 | N/A | no database yet; rule ready (checklist §4) |
| SEC-4.2 | N/A | no synced/private records yet |
| SEC-4.3 | N/A | no downloads yet; rule ready (magic bytes + size + never executed) |
| SEC-4.4 | FAIL (Medium, F-001) | `tools/ci/forbidden_assets.py:19` allowlists `tools/deps/webview2/webview2.zip` as "pinned dependency, review manually" — no sha256 pinned. Settle: pin the hash in `forbidden_assets.py`. Owner: maintainer, due before WebView2 wiring |
| SEC-4.5 | N/A | no `session.json` persistence in tracked code; re-check with F-004 |
| SEC-4.6 | N/A | no rate-limit/IP rows; raw IPs must never be stored |
| SEC-4.7 (PDF 4.5) | N/A | no Supabase/Firebase; nothing leaves the device |
| SEC-5.1 | PASS (follow-up #59) | `normalize_url`/`is_blocked_scheme` `packages/browser/lib.blood:258-281`; tests `lib_tests.blood:33-38`, `main.blood:219-222` reject `file:`, `ftp:`, `javascript:`, `data:`, `about:crash`. Boundary hardening tracked in issue #59 |
| SEC-5.2 | PASS | no `.html`/`.js`/`.ts` files in tree; D-001 gate `tools/ci/d001_ban.py` |
| SEC-5.3 | PASS | scheme allowlist `lib.blood:246` (`http/https/about:start/about:blank`), tests above |
| SEC-5.4 | PASS | no HTTP client in `packages/app` or `packages/browser` (grep `fetch\|socket\|request` → URL strings only) |
| SEC-5.5 | N/A | no redirect parameters; address bar falls back to search (`lib.blood:263,267,269,280`) |
| SEC-5.6 | CAN'T VERIFY | no error UI yet; settle by forcing a load failure and checking the message. Owner: WebView2 wiring issue |
| SEC-5.7 | N/A | nothing persisted yet |
| SEC-5.8 | CAN'T VERIFY | WebView2 options not wired yet; settle at WebView2 engine issue (block popups, site isolation, no page→app bridge) |
| SEC-5.9 | PASS | release ships `SHA256SUMS.txt` (`release.yml`); bundled PDF sha256 recorded above |
| SEC-5.10 | PASS | `packages/app/package.blood:7-8` grants `allow_ffi: true` + `allow_callbacks: ["blood_ui_live_relayout_cb"]` — scoped to the live-relayout callback, justified in threat-model §1 |
| SEC-6.1 | PASS | no polling/retry loops; `SOFT_SLEEP_SECONDS = 60`, `LOW_MEMORY_PERCENT = 8` `lib.blood:3-4` |
| SEC-6.2 | N/A | no client IPs collected |
| SEC-6.3 | N/A | no public API |
| SEC-6.4 | N/A | no public forms |
| SEC-6.5 | PASS | no CORS headers anywhere (no server) |
| SEC-6.6 | PASS | tab suspend/discard `lib.blood:177,218-224`; hard caps re-check with persistence (F-004) |
| SEC-6.7 | N/A | no listener/CSRF surface; rule ready |
| SEC-7.1 | PASS | `package.lock:7-8` blake3 + commit `5e39bf1d…`; `http` pinned `refs/tags/v0.0.26` (`package.lock:39`) |
| SEC-7.2 | PASS | `BLOOD_VERSION = 0.0.26` pin in `ci.yml`; `blood-check`/`blood-test` green on every PR |
| SEC-7.3 | FAIL (Medium, F-002 + F-003) | no audit/Dependabot/CodeQL in any workflow (`Select-String 'secret\|audit\|codeql\|security'` on `.github/workflows/*.yml` → only `release.yml:73`); `actions/checkout@v7` floating (`ci.yml:24,57,78,96,121,179,193`) while `acifani/setup-blood` is SHA-pinned (`ci.yml:180`) |
| SEC-7.4 | CAN'T VERIFY | lifecycle scripts of fetched packages not audited; settle with `blood pkg fetch` review at next toolchain bump. Owner: maintainer |
| SEC-7.5 | N/A | no third-party scripts in app UI |
| SEC-7.6 | CAN'T VERIFY | borrowed-code scan (AGENTS.md/postinstall in fetched packages) not yet run; settle at first `blood pkg fetch` review. Owner: maintainer |
| SEC-8.1 | PASS | `release.yml` builds zip + `SHA256SUMS.txt`, manual dispatch only |
| SEC-8.2 | PASS | no `*.exe` in `git ls-tree` (48 files); `packages/app/.gitignore:2` = `*.exe` |
| SEC-8.3 | N/A | no TLS termination in-app |
| SEC-8.4 | PASS | release file list = exe + LICENSE + THIRD_PARTY_NOTICES (`release.yml`); `.env*`/`.git` ignored |
| SEC-8.5 | PASS | gate tools log no user data |
| SEC-8.6 | CAN'T VERIFY (F-005) | `GET /branches/main/protection` → 404, `required_status_checks: null` — branch protection not enabled, tracked in issue #12. Settle: API returns protection with the `docs/ci-gates.md` checks |
| SEC-8.7 | PASS | `release.yml:73` uses `secrets.GITHUB_TOKEN`, no PAT in repo |
| SEC-9.1 | PASS | no `setInterval`/retry loops in `packages/` |
| SEC-9.2 | N/A | no persistence yet |
| SEC-9.3 | PASS | D-001 Blood-only locked (`docs/DECISIONS.md`, `d001_ban.py`) |
| SEC-9.4 | PASS | soft-sleep/discard bounds `lib.blood:3-4` |
| SEC-10.1 | N/A | nothing leaves the device; required if any remote feature lands |
| SEC-10.2 | PASS | no analytics/ads/telemetry deps in any `package.blood` |
| SEC-10.3 | CAN'T VERIFY (F-004) | history/session persistence + real deletion not implemented; settle when state files land (exclude private/agent tabs) |
| SEC-10.4 | N/A | no accounts |
| SEC-11.1–11.14 | N/A | no auth/diary/OAuth/OTP surface in v1 (threat-model §5); rules carried for re-check |

## Map B — PDF sections 1-13 (pre-launch-security-audit-v2.0.pdf)

| PDF | Status | Reason |
| --- | --- | --- |
| 1 Secrets (1.1-1.4) | PASS | SEC-1.* above: `.env*`/`.dev.vars`/`AUDIT.md` ignored, history scan clean, no secrets in code/logs |
| 2 Login (2.1-2.7) | N/A | no login in LitBrowser v1; SEC-2.*/AUTH rules kept ready |
| 3 Access (3.1-3.6) | MIXED | 3.3 (no debug route in release) PASS, 3.6 (config/state routes off) PASS, 3.1/3.2/3.4/3.5 N/A — no user records |
| 4 Database/files (4.1-4.6) | MIXED | 4.1/4.2 N/A (no DB) with rules ready; 4.3 N/A (no uploads) rule ready; 4.4 FAIL→F-001 (zip sha256); 4.5 N/A (no Supabase) ; backup story → F-004 |
| 5 Input/output (5.1-5.6) | MIXED | 5.1/5.2/5.3 PASS (URL boundary + tests, no HTML); 5.4 PASS (no app fetch); 5.5 PASS; 5.6 CAN'T VERIFY (no error UI yet); 5.8/5.9 PASS (WebView2 review pending = 5.8 CAN'T VERIFY) |
| 6 API abuse (6.1-6.6) | MIXED | 6.1 PASS (bounded retries, sleep constants); 6.2 PASS (no IPs, no `X-Forwarded-For`); 6.3/6.6 N/A (no API); 6.5 PASS (no CORS); 6.7 rule ready for future listener |
| 7 Payments (7.1-7.6) | N/A | no payments |
| 8 AI/MCP (8.1-8.5) | N/A today | no LLM calls shipped; `packages/mcp/lib.blood:3` stub; rules recorded in threat-model T21-T24/T28 |
| 9 Dependencies (9.1-9.4) | MIXED | 9.1 PASS (lockfile pins); 9.2 PASS (toolchain pin + CI tests); 9.3 FAIL→F-002/F-003 (no audit/Dependabot/CodeQL, floating checkout tag); 9.4 CAN'T VERIFY (borrowed-code scan) |
| 10 Deployment (10.1-10.5) | MIXED | 10.1 PASS (SHA256SUMS, dispatch-only); 10.2 PASS (no debug, exe not committed); 10.4 PASS (`.env`/`.git` not shipped); 10.5 PASS (PII-free logs); 10.3 → branch protection F-005 |
| 11 Cost/code health (11.1-11.3) | PASS | no polling, no recursive loops, no duplicate engine (D-001) |
| 12 Privacy/legal (12.1-12.3) | MIXED | 12.1 N/A (no data leaves device — required when remote lands); 12.2 PASS (no analytics/ads); 12.3 CAN'T VERIFY (deletion story = F-004); 12.7 N/A (no accounts) |
| 13 Mobile (13.1-13.7) | N/A | no Expo/mobile app; 13.4 maps to SEC-5.1/5.8 (trusted URLs, minimal bridge) which PASS/CAN'T VERIFY as above |

## Map C — BlackStudy T1-T28

Full table with evidence: [`../threat-model.md`](../threat-model.md) §4. Status
summary: Adopt = T2, T6, T8, T9, T10, T27; N/A = T1, T3, T4, T5, T7, T11-T26
(auth/upload/OAuth/MCP cases — no such surface), T17 (analogue covered by T6),
T24/T28 (rule ready for AI); every N/A carries its reason in the threat model.

| ID | Status | One-line reason |
| --- | --- | --- |
| T1 | N/A | no public writes |
| T2 | Adopt | no HTML/JS in UI, D-001 + WebView2 isolation |
| T3 | N/A | no cookies/sessions |
| T4 | N/A | no admin login |
| T5 | N/A | no IDs/moderation |
| T6 | Adopt | `normalize_url` + tests, hardening #59 |
| T7 | N/A | no DB; parameterized rule ready |
| T8 | Adopt | gitignore + history scan clean |
| T9 | Adopt (F-002/F-003) | lockfile pins; audit tooling missing |
| T10 | N/A (bounds Adopt) | no server; sleep/discard constants |
| T11 | N/A | nothing public to scrape |
| T12 | N/A | no posting |
| T13 | N/A | no credentials |
| T14 | N/A | no OTP |
| T15 | N/A | no accounts |
| T16 | N/A | no cookies; state is local |
| T17 | N/A | no login redirects; address-bar analogue = T6 |
| T18 | N/A | no accounts |
| T19 | N/A | no reset flow |
| T20 | N/A | no accounts |
| T21 | N/A | MCP stub; token rules ready |
| T22 | N/A | no MCP server; consent rules ready |
| T23 | N/A | no OAuth |
| T24 | N/A | no LLM calls; agent-tab rules ready (T27 covers privacy now) |
| T25 | N/A | no uploads; download rules ready |
| T26 | N/A | no profiles |
| T27 | Adopt | private/agent tabs in-process only, no network client; persistence re-check = F-004 |
| T28 | N/A | no AI calls; consent rule ready |

## Map D — BlackStudy AUTH-01..23

Every row: **N/A — no auth surface in v1** (no login, password, session
cookie, OTP, OAuth, phone, profile, ban, or account deletion exists in
LitBrowser). Rules kept in checklist §2/§11; re-check item-by-item before any
sync/auth service ships. Source: BlackStudy `docs/security/auth-logic-bug-list.md`.

| ID | Status | ID | Status | ID | Status |
| --- | --- | --- | --- | --- | --- |
| AUTH-01 | N/A | AUTH-09 | N/A | AUTH-17 | N/A |
| AUTH-02 | N/A | AUTH-10 | N/A | AUTH-18 | N/A |
| AUTH-03 | N/A | AUTH-11 | N/A | AUTH-19 | N/A |
| AUTH-04 | N/A | AUTH-12 | N/A | AUTH-20 | N/A |
| AUTH-05 | N/A | AUTH-13 | N/A | AUTH-21 | N/A |
| AUTH-06 | N/A | AUTH-14 | N/A | AUTH-22 | N/A |
| AUTH-07 | N/A | AUTH-15 | N/A | AUTH-23 | N/A |
| AUTH-08 | N/A | AUTH-16 | | | |

## Findings

| ID | Severity | Finding | Status | Owner / date |
| --- | --- | --- | --- | --- |
| F-001 | Medium | `HARDCODED_ALLOW` webview2.zip has no pinned sha256 (`tools/ci/forbidden_assets.py:19`) | Open | maintainer / before WebView2 wiring |
| F-002 | Medium | No dependency audit, Dependabot, or CodeQL in CI | Open | maintainer / before 0.0.x release |
| F-003 | Medium | `actions/checkout@v7` floating tag (`ci.yml:24` etc.) while setup-blood is SHA-pinned | Open | maintainer / before 0.0.x release |
| F-004 | Medium | Session/history persistence and real deletion not implemented (SEC-4.5/6.6/10.3, T27) | Open | maintainer / with first persistence PR |
| F-005 | Medium | Branch protection not enabled (`required_status_checks: null`), issue #12 | Open | maintainer / before 0.0.x release |
| F-006 | Medium | URL boundary hardening incomplete, issue #59 | Open | maintainer / #59 |

## Residual risk and follow-ups

- [ ] F-001..F-006 as dated above; Medium findings need owner+date (present).
- [ ] WebView2 engine issue must re-run checklist §5 (SEC-5.6/5.8) and threat-model review triggers.

## Verdict

- [x] Ready to merge — no open Critical/High (all open findings are Medium)
- [ ] Blocked — reason:
