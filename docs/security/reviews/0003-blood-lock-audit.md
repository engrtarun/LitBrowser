# Security change review — 0003

- **Change:** Blood lockfile audit in CI (`blood-check`) with self-tests, PR-only run cancellation, docs and required-check list sync (issue #77, F-007).
- **Author / date:** LitBrowser maintainer (agent-assisted) / 2026-12-31
- **PR / commit:** PR for issue #77 (see branch `ci/issue-f007-blood-lock-audit`)
- **Areas touched:** 7 dependencies, 8 release, 3 access (docs/protection record only)
- **New external services / scripts:** none (new local CI script `tools/ci/blood_lock_audit.py`)
- **Storage, downloads, agent tools, server, or external service added:** no (product code and lockfiles unchanged)

## Gate results

| Command | Result | Evidence |
| --- | --- | --- |
| `python tools/ci/test_blood_lock_audit.py` | PASS | 12 tests OK |
| `python tools/ci/blood_lock_audit.py` | PASS | `blood lock audit OK: 2 lockfiles, 27 deps` |
| `python3 tools/ci/check_gate_drift.py` | PASS | `OK: 8 CI gates match docs/ci-gates.md` |
| `python3 tools/ci/test_pr_intake.py` | PASS | 12 tests OK |
| `python3 tools/ci/test_pr_hygiene.py` | PASS | 8 tests OK |
| `python3 tools/ci/test_security_gate.py` | PASS | 16 tests OK |
| `python3 tools/ci/d001_ban.py <changed files>` | PASS | ran on PR changed files |
| `python3 tools/ci/forbidden_assets.py <changed files>` | PASS | ran on PR changed files |
| `blood check` / `blood test` | Not run locally in this worktree | no `.blood` source changed; CI `blood-check` and `blood-test` cover it |

## Checklist evidence

| ID | Status | Evidence (file:line, command, or manual test) |
| --- | --- | --- |
| SEC-1.1 | PASS | No secret added; audit reads committed lockfiles only (`tools/ci/blood_lock_audit.py:1-135`) |
| SEC-3.6 | PASS | `blood-check` step `Blood lockfile audit` (`.github/workflows/ci.yml:215-216`) has no write permission or token use |
| SEC-7.1 | PASS | Every `package.lock` and `packages/*/package.lock` is audited: source allowlist, 40-char commit, `blake3:` digest, path, tag ref, cross-lock match (`tools/ci/blood_lock_audit.py:19-25, 75-110`); current repo locks pass (2 lockfiles, 27 deps) |
| SEC-7.2 | PASS | `BLOOD_VERSION` and `blood pkg fetch` steps unchanged (`.github/workflows/ci.yml:22, 217-220, 231-234`); lock audit runs before fetch |
| SEC-7.3 | PASS | Self-test step added to `pr-hygiene` (`.github/workflows/ci.yml:108-109`); 12 unit tests cover repo locks, bad repo, short SHA, non-blake3 hash, path traversal, branch ref, FFI/callback allowlist, duplicates, cross-lock conflict, missing lock |
| SEC-7.6 | PASS | No dependency added; only CI script/tests, workflow, docs and AGENTS.md updated |
| SEC-8.1 | PASS | Release workflow untouched; `dependabot.yml` untouched |
| SEC-8.4 | PASS | No release artifact or packaging change |
| SEC-8.6 | PASS | `GET /branches/main/protection` and `/branches/source-of-truth/protection` (2026-12-31) return all 8 checks with `strict: true`; both include `pr-intake` and `security-gate`; `docs/ci-gates.md` records the verified list |

## Findings

| ID | Severity | Finding | Status | Owner / date |
| --- | --- | --- | --- | --- |
| F-007 | Medium | Dependabot cannot parse Blood `package.lock`; no automated audit of Blood package updates in CI | Resolved 2026-12-31 in this PR (CI lockfile audit added; covers pin integrity, source allowlist, FFI/callback allowlist) | maintainer |

## Residual risk and follow-ups

- [x] Blood lockfile audit added (`tools/ci/blood_lock_audit.py`) and wired into `blood-check` (issue #77).
- [x] `main` and `source-of-truth` branch protection now require all 8 CI checks (verified 2026-12-31 API reads); `docs/ci-gates.md` and `AGENTS.md` updated. Issue #12 stays open to keep the list in sync.
- [ ] The lock audit has no vulnerability/advisory database and does not open version-bump PRs; Blood dependency bumps stay manual with review evidence.
- [ ] New allowlisted source repo, FFI grant or callback requires an explicit allowlist edit plus security review.

## Verdict

- [x] Ready to merge — no open Critical/High
- [ ] Blocked — reason:
