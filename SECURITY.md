# Security Policy — LitBrowser

LitBrowser is a local-first Windows browser built on Blood + WebView2 COM.
It has **no server, no accounts and no payments**. Everything the user browses
stays on their machine. That small surface is deliberate: every feature that
adds storage, downloads, agent tools, a server, or an external service must go
through the security gate below before it ships.

## Supported versions

| Version | Supported |
| ------- | --------- |
| 0.0.x   | :white_check_mark: |
| < 0.0.x | :x: |

Security fixes land in the next `0.0.x` release through
`.github/workflows/release.yml` only.

## Reporting a vulnerability

Do **not** open a public issue for a suspected vulnerability. Use GitHub
private vulnerability reporting on this repository, or email
**engr.tarundilwal@gmail.com**. Include reproduction steps and impact. Do not
include real secrets, other people's data, or destructive proof-of-concepts.
You can expect an acknowledgement within a few days; if the report is accepted
it ships in the next `0.0.x` patch, if declined you get the reason.

Never claim "100% secure". Say which checks passed — see
[`docs/security/reviews/`](docs/security/reviews/) for the evidence.

## Security gate (mandatory for every change)

1. Read [`docs/security/security-checklist.md`](docs/security/security-checklist.md)
   and mark which areas the change touches.
2. Run the local gates: `python tools/ci/d001_ban.py`, 
   `python tools/ci/forbidden_assets.py`, `python tools/ci/pr_hygiene.py`,
   `blood check`, `blood test` (full list in [`docs/ci-gates.md`](docs/ci-gates.md)).
3. Fill in `docs/security/reviews/NNNN-short-name.md` from the template.
   Every applicable check needs `PASS`, `FAIL`, `NOT APPLICABLE` (with reason),
   or `CAN'T VERIFY` (with what would settle it) **and evidence** (file:line,
   command output, or a manual test note). `PASS` without evidence becomes
   `CAN'T VERIFY`.
4. No merge with an open **Critical** or **High** finding. Medium findings need
   an owner and a date in the review file.
5. Pull requests must include the Security section from
   `.github/pull_request_template.md`, and CI job `security-gate` verifies the
   baseline docs and that section.

Any PR that adds storage, downloads, agent tools, a server, or an external
service must update `docs/security/security-checklist.md` and
`docs/security/threat-model.md` in the same PR.

Agents must follow the same gate. See `AGENTS.md`.

## Non-negotiables

- Never commit `.env`, `.dev.vars`, `AUDIT.md`, tokens, passwords, or the
  user's browsing data. `.gitignore` covers them.
- No secret in shipped code, logs, `package.blood`, or Git history. Rotate a
  leaked secret immediately — revoking beats deleting.
- No C/C++/Rust/JS/Node/Python shim, DLL, sidecar, or HTML chrome (D-001,
  `docs/DECISIONS.md`). The browser is Blood-only.
- Validate every URL and address input at the boundary before it reaches
  WebView2 (`packages/browser/lib.blood` `normalize_url`).
- Never render page or local content as trusted UI. `about:start` and any
  built-in page show generated text only.
- Downloads and bundled assets are type- and size-checked; pinned artifacts
  (`tools/deps/webview2/webview2.zip`) need a pinned sha256.
- WebView2 runs page content isolated; the JS bridge stays minimal and only
  talks to trusted origins (see `docs/security/threat-model.md`, T24).
- Log security events without URLs, history entries, IPs, or tokens.

## Secret storage

| Environment | Location |
| --- | --- |
| Local | none today (no `.env` in v1); if added, `.env*` is git-ignored |
| CI/CD | GitHub Actions repository secrets (`GH_TOKEN` in `release.yml`) |
| Release | `workflow_dispatch` only; tags never come from a branch |

A secret that has ever appeared in a commit, log, screenshot, or chat is
rotated, never just deleted.

## Supported surface

This policy covers the Blood packages in `packages/`, the CI tooling in
`tools/`, the workflows in `.github/workflows/`, and the docs in `docs/`.

See [`docs/security/README.md`](docs/security/README.md) for the full document
map, [`docs/security/threat-model.md`](docs/security/threat-model.md) for the
asset and abuse model, and
[`docs/security/reviews/0001-initial-security-baseline.md`](docs/security/reviews/0001-initial-security-baseline.md)
for the current baseline with evidence.
