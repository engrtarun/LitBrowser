# CI Gates

Machine-readable list of the checks that gate every pull request, and of the
GitHub-side protections that are (or are not yet) active.

## PR checks (`.github/workflows/ci.yml`)

These eight job names are the required status checks for branch protection once
protection is applied (tracked in #12). Until then they still run on every PR
and must be green before merge.

| Job | Runner | What it enforces | Source |
| --- | --- | --- | --- |
| `ancestry-guard` | ubuntu-latest | On push: `github.event.before` must be an ancestor of `github.event.after`. All-zeros `before` and rewritten history fail. | `.github/workflows/ci.yml` |
| `d001-ban` | ubuntu-latest | D-001: Blood only. Fails on `.c .cc .cpp .h .hpp .rs .js .ts .py .html .dll` etc. outside `tools/`, `docs/`, `.github/`. Under `packages/engine/` only `.blood` files are allowed (PR #36 / #22). | `tools/ci/d001_ban.py` |
| `forbidden-chats-assets` | ubuntu-latest | No private chat exports (`INDEX.md`, `.sync_state.json`, `sessions/`, `shots/`, `thumbnails/`), no images/video/audio/archives/binaries, and files over 512 KB outside `tools/`, `docs/`, `.github/` and the pinned `HARDCODED_ALLOW` entry (PR #37 / #23). | `tools/ci/forbidden_assets.py` |
| `pr-hygiene` | ubuntu-latest | Conventional Commits title (`feat`, `fix`, `perf`, `docs`, `refactor`, `test`, `build`, `ci`, `chore`, `revert`), 72 chars max, body references an issue (`Closes #12`). Also runs the `pr-intake` validator self-tests. | `tools/ci/pr_hygiene.py` |
| `pr-intake` | ubuntu-latest | PR intake (brain decision Q10, #43): body closes an open same-repo issue (`Closes/Fixes/Resolves #N`), exactly one `area:*` label, and a milestone. Validator always runs from the base revision. Failed same-repo PRs are auto-drafted and get a sticky comment; draft status is reported but never a gate. | `tools/ci/pr_intake.py` |
| `security-gate` | ubuntu-latest | Security rulebook (issue #47): baseline docs exist (`SECURITY.md` + `docs/security/*` incl. the reference PDF), `SECURITY.md` is real (0.0.x, no placeholder), and the PR body has a `## Security` section with checked boxes and a named `docs/security/reviews/NNNN-*.md` file that exists in the repo and has no open Critical/High finding in its `## Findings` table. Push runs check the baseline only. An empty PR body on a pull request fails. | `tools/ci/security_gate.py` |
| `blood-check` | windows-latest | `blood pkg fetch` + `blood check` (typecheck & ownership) on the pinned toolchain. | `.github/workflows/ci.yml` |
| `blood-test` | windows-latest | `blood pkg fetch` + `blood test` on the pinned toolchain. | `.github/workflows/ci.yml` |

Toolchain pin: `BLOOD_VERSION` in `.github/workflows/ci.yml` (currently
`0.0.26`, same as the local dev machine).

Run the same gates locally before opening a PR:

```sh
python tools/ci/d001_ban.py $(git diff --name-only origin/main...HEAD)
python tools/ci/forbidden_assets.py $(git diff --name-only origin/main...HEAD)
PR_TITLE="..." PR_BODY="Closes #N" python tools/ci/pr_hygiene.py
python tools/ci/test_pr_intake.py
python tools/ci/test_security_gate.py
PR_BODY="..." python tools/ci/security_gate.py
GITHUB_REPOSITORY=engrtarun/LitBrowser PR_BODY="Closes #N" PR_LABELS="area:ci" \
  PR_MILESTONE="M1" PR_DRAFT=false python tools/ci/pr_intake.py
blood pkg fetch && blood check && blood test
```

## GitHub-side protections (verified against the API)

- Branch protection for `main` and `source-of-truth`: **not yet enabled**
  (`GET /branches/main/protection` returns 404 as of 2026-12-31). Issue #12
  applies rulesets with the eight job names above as required checks and no
  bypass. Do not claim protection exists until the API returns it.
- Merges are done manually by the repo owner after checks review. Agents must
  not push directly to `main` or `source-of-truth` and must not merge red PRs.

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
