# Security change review — 0002

- **Change:** Dependabot for GitHub Actions, SHA-pinned workflow actions, bot-aware PR gates, CodeQL default setup (issue #75).
- **Author / date:** LitBrowser maintainer (agent-assisted) / 2026-12-31
- **PR / commit:** PR for issue #75 (see branch `ci/issue-75-dependabot`)
- **Areas touched:** 7 dependencies, 8 release, 3 access (CI workflow tokens/permissions)
- **New external services / scripts:** GitHub Dependabot, GitHub CodeQL (GitHub-hosted repo features; no runtime service added to the app)
- **Storage, downloads, agent tools, server, or external service added:** no (product code unchanged; `.github/` and `tools/ci/` only)

## Gate results

| Command | Result | Evidence |
| --- | --- | --- |
| `python tools/ci/d001_ban.py <files>` | PASS | ran on PR changed files; `d001-ban` job green |
| `python tools/ci/forbidden_assets.py <files>` | PASS | `forbidden-chats-assets OK` on changed files |
| `python tools/ci/pr_hygiene.py` (with `PR_TITLE`/`PR_BODY`) | PASS | `pr-hygiene OK`; `test_pr_hygiene.py` 8 tests OK |
| `python tools/ci/pr_intake.py` (with intake env) | PASS | `pr-intake OK`; `test_pr_intake.py` 12 tests OK |
| `python tools/ci/security_gate.py` | PASS | `test_security_gate.py` 16 tests OK; baseline + PR section checked |
| `python tools/ci/check_gate_drift.py` | PASS | `OK: 8 CI gates match docs/ci-gates.md` |
| `blood check` | Not run locally in this worktree | no Blood source changed; CI `blood-check` covers it |
| `blood test` | Not run locally in this worktree | no Blood source changed; CI `blood-test` covers it |

## Checklist evidence

| ID | Status | Evidence (file:line, command, or manual test) |
| --- | --- | --- |
| SEC-7.1 | PASS | `package.lock` unchanged; Blood lock pinning already recorded in review 0001 (`package.lock:7-8`, `:39-41`) |
| SEC-7.2 | PASS | `BLOOD_VERSION` unchanged in `.github/workflows/ci.yml`; `blood-check`/`blood-test` still run |
| SEC-7.3 | PASS | All workflow actions now SHA-pinned: `.github/workflows/ci.yml:24,57,78,96,124,183,205,206,219,220` (`actions/checkout@3d3c42e5...`, `acifani/setup-blood@ad1446db...`), `litbrowserjr.yml:25,39`, `release.yml:36,123,124`, `stale-prs.yml:27`; enforced by `security_gate.check_pinned_actions()` + `test_all_workflow_actions_are_sha_pinned`; Dependabot + CodeQL enabled (API: `code-scanning/default-setup` state `configured`; `vulnerability-alerts` 204; `automated-security-fixes` enabled) |
| SEC-7.6 | PASS | No new dependency added to the app; only `.github/dependabot.yml` and CI scripts changed |
| SEC-8.1 | PASS | `release.yml` artifacts/SHA256SUMS flow unchanged; only `actions/checkout` ref pinned to SHA |
| SEC-8.2 | PASS | No debug endpoint or release path change; no binary committed |
| SEC-8.4 | PASS | Release zip content list unchanged (`release.yml` unchanged except checkout pin) |
| SEC-1.1 | PASS | No secret added; bot policy matches exact login `dependabot[bot]`, no token handling change |
| SEC-3.3 | PASS | `security-gate` checkout now uses `fetch-depth: 0` for diff; no new write permission granted (`permissions` unchanged) |
| SEC-3.6 | PASS | `dependabot.yml` has no auto-merge/auto-approval; bot gate only exempts limits and requires `type:ci` + `area:ci` + milestone, file scope `.github/workflows/*.yml` or `.github/dependabot.yml`, and SHA-pinned uses |

## Findings

| ID | Severity | Finding | Status | Owner / date |
| --- | --- | --- | --- | --- |
| F-003 | Medium | `actions/checkout@v7` floating tag while setup-blood is SHA-pinned | Resolved 2026-12-31 in this PR (all external `uses:` pinned to 40-char commit SHAs, enforced in `security-gate`) | maintainer |
| F-007 | Medium | Dependabot cannot parse Blood `package.lock`; no automated audit of Blood package updates in CI | Open | maintainer / before 0.0.x release |

## Residual risk and follow-ups

- [ ] Add a Blood lock audit check (issue to be filed); owner: maintainer, before 0.0.x release.
- [x] Dependabot alerts, security updates, and CodeQL default setup verified enabled on the repo (2026-12-31 API reads).
- [x] `pr-intake` and `security-gate` are not yet in `main` required status checks (issue #12); `docs/ci-gates.md` states the verified list.

## Verdict

- [x] Ready to merge — no open Critical/High
- [ ] Blocked — reason:
