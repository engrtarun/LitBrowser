# Threat model — LitBrowser v0.0.x

Last updated: 2026-12-31. Owner: maintainer. Review when the feature surface
changes. Forked from BlackStudy's threat model, rewritten for a local-first
Windows browser (Blood + WebView2 COM, no server, no accounts, no payments).

## 1. What we are protecting

| Asset | Why it matters | Where it lives |
| --- | --- | --- |
| The user's browsing history and session | Private by default; nothing may leave the device | local session state (not yet persisted in tracked code; `BrowserState.to_json` at `packages/browser/lib.blood:283`) |
| Private tabs and agent-grouped tabs | Work/agent context must not leak into shared UI or exports | in-memory tab model (`open_grouped`, `packages/browser/lib_tests.blood:82-84`) |
| The address-bar / URL boundary | One bad `javascript:`/`file:` input reaching WebView2 is code execution or local-file disclosure | `normalize_url` / `is_allowed_url` / `is_blocked_scheme`, `packages/browser/lib.blood:244-281` |
| The Blood toolchain pin | Build-time code execution | `package.lock` (blake3 + commit `5e39bf1df33b6f948a10ad29dc8060682bf0233d`, `refs/tags/v0.0.26`), `BLOOD_VERSION` in `.github/workflows/ci.yml` |
| Pinned binary dependency | WebView2 loader zip must be byte-verified | `tools/deps/webview2/webview2.zip`, allowlisted in `tools/ci/forbidden_assets.py:18-19` |
| GitHub token / release capability | Tags, releases, repo control | GitHub Actions secrets (`GH_TOKEN` in `release.yml:73`) |
| The shipped exe | Users run `lit.exe`; a trojaned build is total compromise | release artifacts `lit-browser-vX.Y.Z-windows-x64.zip` + `SHA256SUMS.txt` |

We store no account data, no emails, no IPs, no analytics. The app makes no
network calls of its own: the only outbound traffic is WebView2 page
navigation the user initiates (URL strings only in `packages/`, no HTTP
client in `packages/app` or `packages/browser`).

## 2. Actors

| Actor | Capability | Goal |
| --- | --- | --- |
| The user | Full local control of the app | Browse privately |
| A malicious website | Anything a page can do inside WebView2 | Escape the renderer, phish, mine, pivot to local files |
| A crafted local input | Typed/pasted address, file name, future download | Reach `javascript:`/`file:`/UNC paths, execute code |
| Compromised dependency or toolchain | Code execution at build time | Trojan the shipped exe |
| Someone with the machine account | Read local session files, history | Reveal browsing after the user cleared it |
| An agent (future MCP/AI) | Tabs, navigation, future tools on behalf of the user | Over-reach into private tabs or trigger actions from page content |
| Maintainer / CI | Push, release | Keep the gates honest |

## 3. Trust boundaries

```
User input (address bar, paste, drops)
        |
        v
normalize_url / is_blocked_scheme  -- rejects bad schemes, falls back to search
        |
        v
WebView2 renderer (untrusted: every web page)  -- isolated, no app bridge to pages
        |
        +--> app UI (Blood) : only title/URL/state messages cross back
        |
        +--> disk (session/state files, future downloads) : app-controlled paths only

CI (GitHub Actions) --> pinned Blood toolchain --> lit.exe --> release zip + SHA256SUMS
```

- Every web page is untrusted. It never executes in the app process; there is
  no `innerHTML`/`eval` surface because built-in UI is Blood, not HTML
  (D-001, `docs/d001-enforcement-matrix.md`).
- The app side never trusts page-supplied paths or URLs: navigation targets
  pass `normalize_url` first (`packages/app/main.blood:210-222` tests include
  `file:///C:/Windows/win.ini`, `javascript:alert(1)`, `ftp://`, `data:`).
- CI is trusted only as far as its pins: `acifani/setup-blood` is SHA-pinned
  (`ci.yml:180`), `actions/checkout@v7` is a floating tag (finding F-003).
- No inbound network listener exists today, so there is no CORS/CSRF surface.
  Any future local HTTP/MCP listener re-opens this model first.

## 4. Abuse cases (BlackStudy T1-T28 mapped)

Status key: **Adopt** = rule active in LitBrowser (evidence below), **N/A** =
not applicable to this stack (reason given; rule kept in the checklist for
re-check), **CAN'T VERIFY** = evidence missing (what would settle it).

| # | BlackStudy abuse case | LitBrowser status | Evidence / reason |
| --- | --- | --- | --- |
| T1 | Bot floods public writes | N/A | No public writes or server; local app. |
| T2 | Stored XSS in user content | Adopt | No raw HTML in app UI (D-001 bans `.html`/JS, `tools/ci/d001_ban.py`); pages isolated in WebView2. |
| T3 | CSRF on authenticated action | N/A | No cookies/sessions/CSRF tokens exist. Re-check if a local HTTP listener lands (SEC-6.7). |
| T4 | Admin password guessing | N/A | No login in v1 (SEC-2.*). |
| T5 | IDOR on moderation | N/A | No IDs, no moderation, no server. |
| T6 | Malicious link input | Adopt | `normalize_url` + `is_blocked_scheme` (`packages/browser/lib.blood:258-281`); tests `lib_tests.blood:33-38` reject `file:`, `ftp:`, `javascript:`, `about:crash`. Hardening tracked in issue #59. |
| T7 | SQL injection | N/A (rule ready) | No database in tracked code (only `std.json.encode`, `packages/browser/lib.blood:284`). When SQLite lands: parameterized queries only, no user-controlled DB path (SEC-4.1). |
| T8 | Secret leakage | Adopt | `.env*`, `.dev.vars`, `AUDIT.md`, `*.zip` git-ignored (`.gitignore`); history scan for `AKIA…`/`ghp_…`/`sk-…`/private-key headers over `git log -p --all` found nothing (2026-12-31). |
| T9 | Dependency compromise | Adopt (gaps = F-002/F-003) | `package.lock` pins every package with blake3 hash + commit `5e39bf1d…`; no audit step / Dependabot / CodeQL yet (Medium findings). |
| T10 | Cost exhaustion | N/A (local bounds Adopt) | No server. Tab suspend + low-memory discard: `SOFT_SLEEP_SECONDS = 60`, `LOW_MEMORY_PERCENT = 8` (`packages/browser/lib.blood:3-4`). |
| T11 | Scraping the catalog | N/A | Nothing served publicly. |
| T12 | Spam with real-looking identity | N/A | No public posting. |
| T13 | Credential stuffing | N/A | No credentials. |
| T14 | OTP brute force | N/A | No OTP. |
| T15 | Account pre-hijack | N/A | No accounts. |
| T16 | Stolen session cookie | N/A | No cookies; session state is local-only. |
| T17 | Open redirect (`sanitizeNextPath`) | N/A (analogue Adopt) | No post-login redirects. The local analogue — address-bar input must not open `javascript:`/`file:` — is covered by T6/#59. |
| T18 | Account enumeration | N/A | No accounts. |
| T19 | Password-reset abuse | N/A | No reset flow. |
| T20 | Malicious account deletion | N/A | No accounts. |
| T21 | Stolen MCP token replay | N/A (rule ready) | `packages/mcp/lib.blood:3` is a `greet()` stub; when tokens land: hash at rest, expiry, revocation, per-token rate limit (SEC-2.* rules kept). |
| T22 | Consent phishing via MCP | N/A (rule ready) | No MCP server yet; require named consent + same-origin POST + no cookies in transport when it lands. |
| T23 | Audience/token confusion | N/A | No OAuth. |
| T24 | Automated spam through connected AI | N/A (rule ready) | No LLM calls in the shipped app. When wired: quota + caps on agent tabs, page content must not trigger app actions, output escaped, never executed (PDF 8). |
| T25 | Malicious upload | N/A (rule ready) | No uploads. Downloads rule: type + magic bytes + size cap, never executed, `nosniff` (SEC-4.3). |
| T26 | Profile defacement via token | N/A | No profiles. |
| T27 | Private content exposed by ID/content routes | Adopt | Private/agent tabs stay in-process; no server, no sync, no network client in `packages/app`/`packages/browser` (grep for `fetch|socket|request` finds only URL strings). Agent groups exist (`open_grouped`, `lib_tests.blood:82-84`). Persistence of session state is not implemented yet — when it lands, private/agent tabs must be excluded or encrypted (SEC-10.3). |
| T28 | Private text sent to an AI without consent | N/A (rule ready) | No AI calls today. When agent features land: private/agent tab content never leaves the device without an explicit per-action consent (PDF 8.4). |

## 5. AUTH-01..23 (BlackStudy auth logic bugs)

All **N/A** for LitBrowser v1: there is no login, no password, no session
cookie, no OTP, no OAuth, no phone number, no profile, no ban/suspension
flow, and no account deletion — every AUTH finding is about one of those.
The rules are kept in `security-checklist.md` §2/§11 and must be re-checked
item by item before any sync/auth service is added. Source:
BlackStudy `docs/security/auth-logic-bug-list.md`.

## 6. Explicit non-goals for v1

- No server, no accounts, no sync, no payments, no analytics, no ads.
- No app-side HTTP client; the user's browser engine is the only network path.
- No bundled AI/LLM calls; `packages/mcp` is a stub.
- No arbitrary file reads from web content; no `file:` navigation.

Adding any of the above requires a new threat-model section, new checklist
items, and a security review in the same PR before merge.

## 7. Review triggers

Revisit this model when: WebView2 engine wiring lands, session/history
persistence is added, a download manager, an updater, an MCP server, an agent
tool, any local HTTP listener, or a new external service is introduced, or a
security review finds a High issue.

## 8. WebView2 engine wiring (PR #80)

The Blood shell now embeds the Microsoft Edge WebView2 runtime through a
pure-Blood cdylib (`packages/engine/lib.blood`, `litengine.dll`).

- **Trust boundary:** rendered web content is untrusted and now runs in an
  embedded browser process next to the shell window. Engine v1 exposes only
  navigation (URL strings from the address bar), bounds sync, and visibility;
  there are no agent tools, no JS bridges, and no `file:` support.
- **Storage:** the engine sets its WebView2 user data folder to
  `%LOCALAPPDATA%\LITBrowser\WebView2` (cookies/cache/profile).
- **External service / download:** `WebView2Loader.dll` is fetched at build
  time from NuGet `Microsoft.Web.WebView2` `1.0.4443.33` in
  `.github/workflows/release.yml` and shipped in the release ZIP. The
  runtime itself is the system-installed Evergreen WebView2 Runtime.
- **Input rules:** the Blood-side `browser` package URL rules are not yet
  enforced inside the embedded engine; the address bar is the only URL input
  in v1.
- **Residual risk:** loader download is version-pinned but not hash-pinned;
  per-site permissions and URL policy enforcement in the engine are follow-ups
  tracked on #58/#53.
