# Security documentation

This folder follows the four-part structure forked from BlackStudy: a policy at
the repository root, a threat model, an enforceable checklist, and immutable
per-change review records. The check definitions come from BlackStudy's
`SEC-*` rulebook and the external `pre-launch-security-audit-v2.0.pdf`,
rewritten for LitBrowser's stack (local Windows app, Blood, WebView2, no
server, no accounts).

| File | Purpose |
| --- | --- |
| [`../../SECURITY.md`](../../SECURITY.md) | Reporting, supported versions, secret storage, non-negotiables |
| [`threat-model.md`](threat-model.md) | Assets, actors, trust boundaries, abuse cases T1-T28 mapped to LitBrowser |
| [`security-checklist.md`](security-checklist.md) | The rulebook every change is tested against (SEC-1..10, PDF sections 1-13) |
| [`change-review-template.md`](change-review-template.md) | Per-change evidence form |
| [`reviews/`](reviews/) | Completed reviews, one file per change |
| [`references/`](references/) | Source attribution and the PDF-to-rulebook map |

## How a review flows

```
change -> classify areas -> run the local gates (docs/ci-gates.md)
       -> fill reviews/NNNN-name.md -> PR Security section
       -> CI (ancestry, d001-ban, forbidden-assets, pr-hygiene,
              pr-intake, security-gate, blood-check, blood-test)
       -> merge (no open Critical/High) -> release via workflow_dispatch
```

The checklist is intentionally stricter than the current feature set. Items
that do not apply are marked `N/A` with one line explaining why — never left
blank. Every PDF section (1-13), every BlackStudy `SEC-*`/`T*`/`AUTH-*` ID
appears in the map in
[`reviews/0001-initial-security-baseline.md`](reviews/0001-initial-security-baseline.md)
with `PASS` / `FAIL` / `N/A` / `CAN'T VERIFY` and a reason.

## What is committed and what is not

- **Committed:** this folder, the checklist, the template, completed reviews
  with masked evidence, reference attribution, and the reference PDF
  (`references/pre-launch-security-audit-v2.0.pdf`, committed by owner decision
  2026-12-31, sha256 recorded in the baseline review).
- **Not committed:** `AUDIT.md` (local working report, git-ignored), raw logs
  that contain browsing data or personal data, any `.env`/`.dev.vars` value.

## Updating the rulebook

A new feature that introduces a new class of risk (storage, downloads, agent
tools, a server, an external service, an updater) must update the checklist and
threat model **in the same PR**, before implementation. Note the source of the
new rule.
