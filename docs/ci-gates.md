# CI Gates

Machine-readable list of the checks that gate every pull request. Branch
protection on `main` and `source-of-truth` requires exactly these job names;
nothing merges without all six green.

| Job | Runner | What it enforces | Source |
| --- | --- | --- | --- |
| `ancestry-guard` | ubuntu-latest | On push: `github.event.before` must be an ancestor of `github.event.after`. All-zeros `before` (branch creation / force push) and rewritten history fail. On PR: linear history + strict up-to-date come from branch protection. | `.github/workflows/ci.yml` |
| `d001-ban` | ubuntu-latest | D-001: Blood only. Fails on any `.c .cc .cpp .h .hpp .rs .js .ts .py .html .dll` etc. outside `tools/`, `docs/`, `.github/`; `packages/engine/**` is always a violation. | `tools/ci/d001_ban.py` |
| `forbidden-chats-assets` | ubuntu-latest | No private chat exports (`INDEX.md`, `.sync_state.json`, `sessions/`, `shots/`, `thumbnails/`), no images/video/audio/archives/binaries, nothing over 512 KB outside the allowlist. | `tools/ci/forbidden_assets.py` |
| `pr-hygiene` | ubuntu-latest | Conventional Commits title, ≤72 chars, body references an issue (`Closes #12`). | `tools/ci/pr_hygiene.py` |
| `blood-check` | windows-latest | `blood pkg fetch` + `blood check` (typecheck & ownership) on the pinned toolchain. | `.github/workflows/ci.yml` |
| `blood-test` | windows-latest | `blood pkg fetch` + `blood test` on the pinned toolchain. | `.github/workflows/ci.yml` |

Toolchain pin: `BLOOD_VERSION` in `.github/workflows/ci.yml` (currently
`0.0.26`, same as the local dev machine).

Run the same gates locally before opening a PR:

```sh
python tools/ci/d001_ban.py $(git diff --name-only origin/main...HEAD)
python tools/ci/forbidden_assets.py $(git diff --name-only origin/main...HEAD)
blood pkg fetch && blood check && blood test
```

Rules that no agent may override:

- No direct push to `main` or `source-of-truth`. Branch protection with
  `enforce_admins` on.
- No merge with a failing or missing required check, no admin bypass, no
  "temporary shim" exemption agreed in chat.
- Tags and releases come from the release workflow only, never from a branch.
- GitHub API state wins over any chat claim about the repo.
