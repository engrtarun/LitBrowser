# CI Gates

Machine-readable list of the checks that gate every pull request, and of the
GitHub-side protections that are (or are not yet) active.

## PR checks (`.github/workflows/ci.yml`)

These eight job names are the required status checks on `main` and
`source-of-truth` (issue #12). They run on every PR and must be green before
merge.

Pull-request runs use `concurrency` with `cancel-in-progress` only for
`pull_request` events, so a superseded PR run (for example after a label or
milestone edit) is cancelled; pushes to protected branches always finish.

| Job | Runner | What it enforces | Source |
| --- | --- | --- | --- |
| `ancestry-guard` | ubuntu-latest | On push: `github.event.before` must be an ancestor of `github.event.after`. All-zeros `before` and rewritten history fail. | `.github/workflows/ci.yml` |
| `d001-ban` | ubuntu-latest | D-001: Blood only. Fails on `.c .cc .cpp .h .hpp .rs .js .ts .py .html .dll` etc. outside `tools/`, `docs/`, `.github/`. Under `packages/engine/` only `.blood` files are allowed (PR #36 / #22). | `tools/ci/d001_ban.py` |
| `forbidden-chats-assets` | ubuntu-latest | No private chat exports (`INDEX.md`, `.sync_state.json`, `sessions/`, `shots/`, `thumbnails/`), no images/video/audio/archives/binaries, and files over 512 KB outside `tools/`, `docs/`, `.github/` and the pinned `HARDCODED_ALLOW` entry (PR #37 / #23). | `tools/ci/forbidden_assets.py` |
| `pr-hygiene` | ubuntu-latest | Conventional Commits title (`feat`, `fix`, `perf`, `docs`, `refactor`, `test`, `build`, `ci`, `chore`, `revert`), 72 chars max, body references an issue (`Closes #12`). Also runs the `pr-intake` and `pr-hygiene` validator self-tests. Dependabot (`dependabot[bot]` only, #75): title must be `ci(deps): ...` (<=72 chars) and the body issue link is waived. | `tools/ci/pr_hygiene.py` |
| `pr-intake` | ubuntu-latest | PR intake (brain decision Q10, #43): body closes an open same-repo issue (`Closes/Fixes/Resolves #N`), exactly one `area:*` label, and a milestone. Validator always runs from the base revision. Failed same-repo PRs are auto-drafted and get a sticky comment; draft status is reported but never a gate. Dependabot (`dependabot[bot]` only, #75): closing-issue link waived; still needs `type:ci`, exactly one `area:ci` label, and a milestone. Lookalike author strings get no exemption. | `tools/ci/pr_intake.py` |
| `security-gate` | ubuntu-latest | Security rulebook (issue #47): baseline docs exist (`SECURITY.md` + `docs/security/*` incl. the reference PDF), `SECURITY.md` is real (0.0.x, no placeholder), and the PR body has a `## Security` section with checked boxes and a named `docs/security/reviews/NNNN-*.md` file that exists in the repo and has no open Critical/High finding in its `## Findings` table. Push runs check the baseline only. An empty PR body on a pull request fails. Dependabot (`dependabot[bot]` only, #75): review file waived, but changed files must stay inside `.github/workflows/*.yml` or `.github/dependabot.yml` and every external `uses:` must be pinned to a 40-char commit SHA. | `tools/ci/security_gate.py` |
| `blood-check` | windows-latest | Blood lockfile audit (`blood_lock_audit.py`: allowlisted source repo, 40-char commit pin, `blake3:` digest, `pkg/` path, version-tag refs, cross-lock consistency, FFI/callback allowlist) + `blood pkg fetch` + `blood check` (typecheck & ownership) on the pinned toolchain. | `tools/ci/blood_lock_audit.py`, `.github/workflows/ci.yml` |
| `blood-test` | windows-latest | `blood pkg fetch` + `blood test` on the pinned toolchain. | `.github/workflows/ci.yml` |

Toolchain pin: `BLOOD_VERSION` in `.github/workflows/ci.yml` (currently
`0.0.26`, same as the local dev machine).

Run the same gates locally before opening a PR:

```sh
python tools/ci/d001_ban.py $(git diff --name-only origin/main...HEAD)
python tools/ci/forbidden_assets.py $(git diff --name-only origin/main...HEAD)
PR_TITLE="..." PR_BODY="Closes #N" python tools/ci/pr_hygiene.py
python tools/ci/test_pr_intake.py
python tools/ci/test_pr_hygiene.py
python tools/ci/test_security_gate.py
python tools/ci/test_blood_lock_audit.py
python tools/ci/blood_lock_audit.py
PR_BODY="..." python tools/ci/security_gate.py
GITHUB_REPOSITORY=engrtarun/LitBrowser PR_BODY="Closes #N" PR_LABELS="area:ci" \
  PR_MILESTONE="M1" PR_DRAFT=false python tools/ci/pr_intake.py
blood pkg fetch && blood check && blood test
```

## GitHub-side protections (verified against the API)

- Branch protection on `main` and `source-of-truth`: **enabled**, strict
  up-to-date required, `enforce_admins` on, required checks `ancestry-guard`,
  `d001-ban`, `forbidden-chats-assets`, `pr-hygiene`, `pr-intake`,
  `security-gate`, `blood-check`, `blood-test` (`GET
  /branches/<branch>/protection` on 2026-12-31). `source-of-truth` also requires
  linear history and resolved conversations. Tracked in issue #12: keep this
  list in sync whenever a job is added or renamed.
- Merges are done manually by the repo owner after checks review. Agents must
  not push directly to `main` or `source-of-truth` and must not merge red PRs.

## Dependabot (`.github/dependabot.yml`, issue #75)

- Ecosystem: `github-actions` only, weekly, grouped minor/patch PRs, labels
  `type:ci` + `area:ci`, milestone M1, commit titles `ci(deps): ...`.
- Dependabot cannot parse Blood `package.lock`, so Blood packages are not
  covered by Dependabot version updates. The `blood-check` job audits every
  `package.lock` and `packages/*/package.lock` (issue #77, F-007): allowlisted
  source repo (`https://github.com/anomalyco/blood.git`), 40-char commit pin,
  `blake3:` digest, `pkg/` path, `refs/tags/vX.Y.Z` refs only, matching copies
  across lockfiles, `allow_ffi` only for `ui` / `ui.app`, callbacks only
  `blood_ui_live_relayout_cb`. New source repos, FFI grants or callbacks need an
  explicit change to the allowlist in `tools/ci/blood_lock_audit.py` and review
  evidence. The audit has no advisory database; Blood version bumps stay manual.
- No auto-merge and no auto-approval. Dependabot PRs go through the same
  required checks and manual owner merge.
- Bot-aware gate rules are limited to the exact `dependabot[bot]` login:
  `pr-intake` waives only the closing-issue link (still needs `type:ci`, one
  `area:ci`, milestone); `pr-hygiene` waives the body issue link and requires
  `ci(deps): ...` titles; `security-gate` waives only the human review file and
  requires changed files inside `.github/workflows/*.yml` or
  `.github/dependabot.yml` plus SHA-pinned `uses:` refs.
- CodeQL default setup is enabled for `actions` and `python`; Dependabot
  alerts and security updates are enabled on the repo (no automated fix PRs
  merged without passing checks).

## Releases (`.github/workflows/release.yml`)

- Trigger: manual `workflow_dispatch` only; merges to `main` never release by
  themselves. Inputs: `bump` (`auto-0.0.x`, `patch`, `minor`, `major`) and
  `dry_run`.
- Versioning while on `0.0.x`: every releasable change (`feat`, `fix`, `perf`,
  `revert`, or a breaking change) bumps the patch digit only, so releases go
  v0.0.1 -> v0.0.2 -> v0.0.3. Minor/major bumps happen only when explicitly
  forced via `bump`.
- Artifacts: `lit-browser-vX.Y.Z-windows-x64.zip` (app exe + `LICENSE` +
  `THIRD_PARTY_NOTICES.md`) and `SHA256SUMS.txt`, built on `windows-latest`
  with the pinned Blood toolchain. `dry_run=true` builds and prints the
  version without tagging or publishing (PR #25 / #18).
- Tags and releases come from the release workflow only, never from a branch.

## LitBrowserJr bot (`.github/workflows/litbrowserjr.yml`)

- App: `LitBrowserJR` (App ID `6472854`), installed on `engrtarun/LitBrowser`
  only, webhook disabled.
- Trigger: comment `/litbrowserjr <prompt>` or `/lbjr <prompt>` on an issue, a
  PR, or a PR review line. Only comments by `engrtarun` run the workflow.
- Token: `actions/create-github-app-token@v3.5.0` exchanges the App private
  key for an installation token (contents/issues/pull-requests write; checks,
  statuses, actions read).
- Model: `opencode run --standalone --auto --model "$OPENCODE_MODEL"` with
  `GROQ_API_KEY`. `OPENCODE_MODEL` is a repository variable.
- Required secrets: `LITBROWSERJR_PRIVATE_KEY`, `GROQ_API_KEY`.
  Required variables: `LITBROWSERJR_APP_ID`, `LITBROWSERJR_CLIENT_ID`,
  `OPENCODE_MODEL`.
- Skills: the bot reads `.opencode/skills/` (our-voice, web-research,
  source-driven-development, code-review-and-quality) so replies are friendly
  English with real links and concrete code suggestions.
- Boundaries: no direct push to `main`, no fork code execution, no merge
  unless the comment says `merge` and all required checks pass.

## Issue labels (`.github/workflows/issue-labels.yml`)

- Trigger: `issues` `opened` / `edited`.
- Every issue form asks for `type:*`, `area:*`, `priority:*`; the workflow
  applies the selected labels automatically so no issue stays unlabeled.
- Rule: never create or leave an issue without at least one `type:*`, one
  `area:*`, one `priority:*` label and a milestone.

## Rules that no agent may override

- No direct push to `main` or `source-of-truth`.
- No merge with a failing or missing required check, no admin bypass, no
  "temporary shim" exemption agreed in chat.
- GitHub API state wins over any chat claim about the repo.
