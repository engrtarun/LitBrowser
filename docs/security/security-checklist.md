# Security checklist — LitBrowser

The enforceable rulebook for LitBrowser, forked from BlackStudy's `SEC-*`
structure and rewritten for this stack (local Windows app, Blood + WebView2,
no server, no accounts). Every change is tested against the applicable rows and
the result is recorded in `reviews/NNNN-*.md`.

Legend: **Critical / High / Medium / Low** = severity if the rule is broken.
`N/A` must include a reason. `CAN'T VERIFY` must say what evidence is missing.
`PASS` without file:line or command output becomes `CAN'T VERIFY`.

## How to run the gate

```sh
python tools/ci/d001_ban.py $(git diff --name-only origin/main...HEAD)
python tools/ci/forbidden_assets.py $(git diff --name-only origin/main...HEAD)
PR_TITLE="..." PR_BODY="Closes #N" python tools/ci/pr_hygiene.py
python tools/ci/security_gate.py
blood pkg fetch && blood check && blood test
```

Then fill `change-review-template.md`. No merge with open Critical/High.

---

## 1. Secrets and keys (PDF 1)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-1.1 | Critical | No secret in shipped code, `package.blood`, logs, or release notes. | Grep for key-shaped strings in `packages/`; review `release.yml`. |
| SEC-1.2 | Critical | `.env*`, `.dev.vars`, `AUDIT.md` are git-ignored; no real secret in the working tree or history. | `git check-ignore .env .dev.vars AUDIT.md`; `git log -p --all` pattern scan. |
| SEC-1.3 | High | Secrets come from GitHub Actions secrets only. No hardcoded fallback token. | Read `.github/workflows/release.yml` (`GH_TOKEN`). |
| SEC-1.4 | High | No secrets, tokens, IPs, or browsing data in logs or error output. | Grep `print`/log calls in `tools/` and `packages/`. |
| SEC-1.5 | Medium | Dev and release use distinct credentials; a leaked secret is revoked, never just deleted. | Release notes; GitHub secret list. |

## 2. Login and sessions (PDF 2) — N/A in v1, rule ready

LitBrowser v1 has **no login, no accounts, no cookies, no OTP, no OAuth**.
All of SEC-2.* and AUTH-01..23 are `NOT APPLICABLE — no auth surface in v1`
until a sync/auth service is proposed. If one ever lands, the rules become:
server-side verification, argon2/bcrypt/PBKDF2, no default password,
HttpOnly/Secure/SameSite cookies with expiry + revocation, exact redirect
allowlist, no tokens in localStorage (BlackStudy AUTH-01..23 re-check).

## 3. Access control (PDF 3)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-3.1 | Critical | N/A — no user records or roles in v1. | — |
| SEC-3.2 | Critical | N/A — no contributions/approval flow in v1. | — |
| SEC-3.3 | High | No debug, test, seed, or dev-only route is reachable in a release build. Release is `workflow_dispatch` from a tag only. | Audit `release.yml`; no `debug`/`test` flags in `packages/app/main.blood`. |
| SEC-3.4 | High | N/A — no server actions in v1. | — |
| SEC-3.5 | Medium | Config and state are not exposed through any route or UI; no admin panel exists. | Grep for routes/listeners: none in tracked code. |
| SEC-3.6 | High | Local state files are written only to app-controlled paths; no user-controlled file path is opened for write. | When persistence lands: review path construction in `packages/app`. |
| SEC-3.7 | Medium | N/A — no web routes to de-index. | — |

## 4. Database and file storage (PDF 4)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-4.1 | Critical | When SQLite/state stores land: parameterized queries only, never string-built SQL; no user-controlled DB path. | Grep for query construction when added. |
| SEC-4.2 | Medium | Any future synced/private record uses random IDs, not sequential ones. | Schema review when added. |
| SEC-4.3 | High | Downloads: type + magic bytes + size cap checked, saved to an app-controlled path, **never auto-executed**; no user-controlled file path. | Download manager design review when added. |
| SEC-4.4 | High | Pinned binary assets have a pinned sha256. `HARDCODED_ALLOW = {"tools/deps/webview2/webview2.zip"}` (`tools/ci/forbidden_assets.py:18-19`) must carry a pinned hash, not "review manually". | `forbidden_assets.py`; baseline finding F-001. |
| SEC-4.5 | Medium | Session/history state has a documented backup/restore story; prune works. | `session.json` persistence not implemented yet — N/A until then (F-004 tracks it). |
| SEC-4.6 | Medium | N/A — no rate-limit/IP-hash rows exist; raw IPs must never be stored if any remote feature lands. | — |
| SEC-4.7 (PDF 4.5) | Medium | N/A — no Supabase/Firebase/RLS; nothing leaves the device. | — |

## 5. Input and output (PDF 5)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-5.1 | Critical | Every URL/address input is validated at the boundary before WebView2 sees it: scheme allowlist, reject `javascript:`, `file:`, UNC, control characters. | `normalize_url` (`packages/browser/lib.blood:258-281`), tests `lib_tests.blood:33-38`, `main.blood:219-222`; hardening tracked in #59. |
| SEC-5.2 | Critical | No raw HTML/JS in app UI. No `innerHTML`, `eval`, no `.html`/`.js` files (D-001). | `python tools/ci/d001_ban.py`; `docs/d001-enforcement-matrix.md`. |
| SEC-5.3 | High | Address input allows only `http:`/`https:`/`about:`; anything else falls back to search, never navigates. | `is_allowed_url`/`is_blocked_scheme` (`lib.blood:244-256`); unit tests above. |
| SEC-5.4 | High | The app makes no server-side fetch of user-supplied URLs; no app-side HTTP client exists. | Grep `fetch|socket|request` in `packages/` — URL strings only. |
| SEC-5.5 | Medium | No open redirect: no `redirect`/`next` parameter exists; address bar never hands a raw external target to app chrome. | `normalize_url` fallback path. |
| SEC-5.6 | High | Errors shown to the user are generic: no stack traces, no local paths, no memory dumps in UI. | Force an error; inspect UI. |
| SEC-5.7 | Medium | Input size caps on anything persisted (title/URL/history rows). | Applies when persistence lands. |
| SEC-5.8 | High | WebView2 hardening: block popup abuse, keep site isolation, never grant the page app capabilities; no PDF/plugin scripting enabled beyond defaults without review. | WebView2 wiring review (upcoming issue); WebView2 options audit. |
| SEC-5.9 | Medium | Bundled assets and future downloads served with `nosniff` + `Content-Disposition` where applicable; pinned sha256 for bundled PDF/assets. | Release zip has `SHA256SUMS.txt` (`release.yml`); PDF sha256 in `reviews/0001`. |
| SEC-5.10 (PDF 5.9) | Medium | `package.blood` capability grants are justified and scoped: `allow_ffi: true` + `allow_callbacks: ["blood_ui_live_relayout_cb"]` (`packages/app/package.blood:7-8`). | Read grants on every `package.blood` change. |

## 6. Abuse protection (PDF 6)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-6.1 | High | Bounded retries and no wasteful polling. Sleep/discard constants: `SOFT_SLEEP_SECONDS = 60`, `LOW_MEMORY_PERCENT = 8` (`packages/browser/lib.blood:3-4`). | Grep `setInterval`/retry loops in `packages/`. |
| SEC-6.2 | High | N/A — no client IP is collected or stored; never trust `X-Forwarded-For` if a listener ever lands. | — |
| SEC-6.3 | Critical (prod) | N/A — no public API in v1. | — |
| SEC-6.4 | Medium | N/A — no public forms in v1. | — |
| SEC-6.5 | Medium | No CORS wildcard: any future local listener is same-origin only, no `Access-Control-Allow-Origin: *`. | Grep `Access-Control` — none today. |
| SEC-6.6 | Medium | No unbounded tab/session growth: tab counts and history rows are capped; soft-sleep/discarded states reclaim memory. | `lib.blood:177,218-224`; caps review when persistence lands. |
| SEC-6.7 | High | CSRF/origin checks required for any future local HTTP/MCP listener before it ships. | Re-check on listener introduction. |

## 7. Dependencies and supply chain (PDF 9)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-7.1 | High | Lockfile committed; every package pinned by blake3 hash + commit, `http` pinned to `refs/tags/v0.0.26`. | `package.lock` (e.g. `:7-8`, `:39-41`). |
| SEC-7.2 | High | Toolchain pin matches `BLOOD_VERSION` in `ci.yml`; `blood check`/`blood test` green before merge. | `docs/ci-gates.md`; CI run. |
| SEC-7.3 | Medium | CI actions SHA-pinned (`actions/checkout` is a floating `@v7` — finding F-003); no audit/Dependabot/CodeQL yet (finding F-002). | `.github/workflows/*.yml`. |
| SEC-7.4 | High | Every dependency with a lifecycle script is reviewed before first fetch. | `package.lock` review; `blood pkg fetch` output. |
| SEC-7.5 | Medium | N/A — no third-party browser scripts injected into app UI. | — |
| SEC-7.6 | Medium | Borrowed code/instruction files are reviewed: no `AGENTS.md`/postinstall in a dependency may exfiltrate or persist code. | Review `AGENTS.md`/instructions in fetched packages. |

## 8. Deployment and configuration (PDF 10)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-8.1 | High | Release artifacts are integrity-checked: zip + `SHA256SUMS.txt` from `release.yml` only; users verify before running. | `release.yml`; published assets. |
| SEC-8.2 | High | No debug endpoints or verbose errors in a release path; `lit.exe` is built by CI, never committed (`.gitignore` + `packages/app/.gitignore:2`). | `git ls-tree -r HEAD` shows no `*.exe`. |
| SEC-8.3 | Medium | N/A — no TLS termination in-app; HTTPS is the default scheme (`lib.blood:246`). | — |
| SEC-8.4 | Medium | `.env`, `.git`, backups, session files are not shipped inside the release zip. | Inspect `release.yml` file list (exe + LICENSE + THIRD_PARTY_NOTICES). |
| SEC-8.5 | Medium | Security events logged without URLs, history, IPs, or tokens. | Log review in `tools/`. |
| SEC-8.6 | Medium | Branch protection with required checks (issue #12) before the 0.0.x release; no admin bypass. | `GET /branches/main/protection`. |
| SEC-8.7 | Medium | Deploy uses GitHub-provided `GITHUB_TOKEN`, never a PAT in the repo. | `release.yml:73`. |

## 9. Cost and code health (PDF 11)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-9.1 | Medium | No polling loops, no recursive loops, no unbounded retries. | Grep `setTimeout`/`setInterval` in loops. |
| SEC-9.2 | Medium | State reads/writes are bounded; no N+1 over tab/history rows. | Code review when persistence lands. |
| SEC-9.3 | Low | No duplicate or fallback engine implementations — D-001 locked Blood-only (`docs/DECISIONS.md`). | `d001_ban.py`. |
| SEC-9.4 | Medium | Memory stays bounded: soft-sleep after 60s idle, discard under 8% free (`lib.blood:3-4`). | `lib_tests.blood` suspend tests. |

## 10. Privacy and legal (PDF 12)

| ID | Sev | Rule | How to verify |
| --- | --- | --- | --- |
| SEC-10.1 | Medium | N/A in v1 — no data leaves the device, so no privacy policy page is required yet. Required the moment any remote feature lands. | Grep for network clients; threat-model §6. |
| SEC-10.2 | Medium | Data minimisation: no analytics, no ads, no telemetry, no raw IPs — ever, unless explicitly added through this rulebook. | `package.blood` deps; threat-model §1. |
| SEC-10.3 | Medium | Real deletion: cleared history/session state is actually removed from disk once persistence exists; private/agent tabs are excluded from any export. | Not implemented yet (F-004) — re-check with persistence. |
| SEC-10.4 | Low | N/A — no accounts, so no under-18 flow. | — |

## 11. Visitor authentication (BlackStudy SEC-11.*) — N/A in v1

SEC-11.1..11.14 (passwords, sessions, OTP, OAuth, redirects, reset, diary
visibility) are all `NOT APPLICABLE — no auth, no diary, no user content in
LitBrowser v1`. Carried forward unchanged for the day a sync/auth service is
proposed; re-check every row then (see `threat-model.md` §5).

---

## PDF section → checklist map (summary)

| PDF section | Checklist | v1 status |
| --- | --- | --- |
| 1 Secrets | SEC-1.* | applicable |
| 2 Login/sessions | SEC-2.* | N/A — no login, rule ready |
| 3 Access | SEC-3.* | 3.3/3.5/3.6 applicable; rest N/A |
| 4 Database/files | SEC-4.* | 4.1-4.4 rules ready, 4.4/4.5 apply now; 4.6/4.7 N/A |
| 5 Input/output | SEC-5.* | applicable (URL boundary, WebView2) |
| 6 API abuse | SEC-6.* | 6.1/6.5/6.6/6.7 apply; rest N/A |
| 7 Payments | — | N/A — no payments |
| 8 AI/MCP | — | N/A today; rules in threat-model T21-T24, T28 |
| 9 Dependencies | SEC-7.* | applicable |
| 10 Deployment | SEC-8.* | applicable |
| 11 Cost/health | SEC-9.* | applicable |
| 12 Privacy | SEC-10.* | 10.2 applies; rest N/A until remote features |
| 13 Mobile | — | N/A; 13.4 → SEC-5.1/5.8 (trusted URLs, minimal bridge) |

Per-ID statuses with evidence for the current tree live in
[`reviews/0001-initial-security-baseline.md`](reviews/0001-initial-security-baseline.md).

## Release blockers

- Any open **Critical** or **High** finding.
- `blood check` or `blood test` failing.
- A PR without the Security section or a `reviews/NNNN-*.md` file.
- A PR that adds storage, downloads, agent tools, a server, or an external
  service without updating this checklist and `threat-model.md`.
- Branch protection not applied before the 0.0.x release (issue #12).

## Appendix - WebView2 engine (PR #80)

- **Storage (SEC-4.*):** WebView2 user data folder is explicit
  (`%LOCALAPPDATA%\LITBrowser\WebView2`); no other files are written.
- **Input (SEC-5.*):** engine v1 only navigates to the URL string passed by the
  shell address bar; no HTML injection, no JS bridge, no `file:` scheme.
- **Dependencies / release (SEC-7.*, SEC-8.*):** `WebView2Loader.dll` is
  downloaded at build time from NuGet `Microsoft.Web.WebView2`
  `1.0.4443.33` and included in the release ZIP; `litengine.dll` is built
  from Blood source in the same workflow.
