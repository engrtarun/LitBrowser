# Security change review — NNNN

- **Change:** <!-- one line -->
- **Author / date:**
- **PR / commit:**
- **Areas touched:** <!-- 1 secrets, 2 auth (N/A v1), 3 access, 4 storage, 5 input, 6 abuse, 7 deps, 8 release, 9 cost, 10 privacy -->
- **New external services / scripts:**
- **Storage, downloads, agent tools, server, or external service added:** <!-- yes/no; yes = checklist + threat model updated in this PR -->

## Gate results

| Command | Result | Evidence |
| --- | --- | --- |
| `python tools/ci/d001_ban.py <files>` | | |
| `python tools/ci/forbidden_assets.py <files>` | | |
| `python tools/ci/pr_hygiene.py` (with `PR_TITLE`/`PR_BODY`) | | |
| `python tools/ci/pr_intake.py` (with intake env) | | |
| `python tools/ci/security_gate.py` | | |
| `blood check` | | |
| `blood test` | | |

## Checklist evidence

Only applicable rows. `PASS` needs file:line or command output; `N/A` needs a
reason; `CAN'T VERIFY` needs what would settle it and an owner.

| ID | Status | Evidence (file:line, command, or manual test) |
| --- | --- | --- |
| SEC-1.1 | | |
| SEC-1.2 | | |
| SEC-1.3 | | |
| SEC-1.4 | | |
| SEC-3.3 | | |
| SEC-3.6 | | |
| SEC-4.1 | | |
| SEC-4.2 | | |
| SEC-4.3 | | |
| SEC-4.4 | | |
| SEC-4.5 | | |
| SEC-5.1 | | |
| SEC-5.2 | | |
| SEC-5.3 | | |
| SEC-5.4 | | |
| SEC-5.5 | | |
| SEC-5.6 | | |
| SEC-5.8 | | |
| SEC-5.9 | | |
| SEC-6.1 | | |
| SEC-6.5 | | |
| SEC-6.7 | | |
| SEC-7.1 | | |
| SEC-7.3 | | |
| SEC-7.6 | | |
| SEC-8.1 | | |
| SEC-8.2 | | |
| SEC-9.1 | | |
| SEC-9.3 | | |
| SEC-10.2 | | |
| SEC-10.3 | | |

Add or remove rows as the change requires. Do not delete a row to avoid a
failure. Rows marked `N/A` in the checklist (SEC-2.*, most of SEC-4.5, SEC-11.*)
stay `N/A` until a sync/auth service exists.

## Findings

| ID | Severity | Finding | Status | Owner / date |
| --- | --- | --- | --- | --- |
| | | | | |

## Residual risk and follow-ups

- [ ] <!-- item, owner, date -->

## Verdict

- [ ] Ready to merge — no open Critical/High
- [ ] Blocked — reason:
