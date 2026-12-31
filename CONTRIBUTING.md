# Contributing to LIT Browser

Read [`AGENTS.md`](AGENTS.md) and [`docs/SOURCE_OF_TRUTH.md`](docs/SOURCE_OF_TRUTH.md) before touching the project. Canonical workspace is `C:\Users\pocot\LIT-Browser`; this repository mirrors it.

## Ground rules

- **Blood only (D-001).** No C, C++, Rust, JavaScript/Node, Python or other language shims, DLLs, sidecars, or HTML chrome in the product runtime. See [`docs/DECISIONS.md`](docs/DECISIONS.md).
- **No direct pushes to `main` or `source-of-truth`.** Open a PR; branch protection requires all 8 checks in [`docs/ci-gates.md`](docs/ci-gates.md) and linear history.
- **Issue first.** Reuse an existing open issue or open a new one with `type:*`, `area:*`, `priority:*` labels and a milestone. One issue = one branch = one PR.
- **Work in an isolated worktree** under `%TEMP%` (`git worktree add "$env:TEMP\lit-wt-<name>" -b <branch> origin/main`). Never switch branches or commit in the shared checkout.
- **Never commit** private chat exports, screenshots, binaries, `.env`, tokens, or files over 512 KB outside allowed prefixes. `tools/ci/forbidden_assets.py` enforces this.
- **Code of conduct:** participation is governed by [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## Local workflow

1. Check live GitHub state first (`gh issue list`, `gh pr list`, `gh api`). GitHub API state wins over any chat claim.
2. Read `docs/SOURCE_OF_TRUTH.md` and `docs/ci-gates.md`; claim the issue before editing (`status:in-progress`, remove `status:needs-triage`).
3. Make the smallest verifiable change in your worktree. Do not edit, rename or delete a workflow job without updating `docs/ci-gates.md` in the same PR.
4. Run local gates before pushing:

```sh
python tools/ci/d001_ban.py $(git diff --name-only origin/main...HEAD)
python tools/ci/forbidden_assets.py $(git diff --name-only origin/main...HEAD)
python tools/ci/check_gate_drift.py
python tools/ci/pr_hygiene.py
python tools/ci/pr_intake.py
python tools/ci/security_gate.py
blood pkg fetch && blood check && blood test
```

5. Fill in `docs/security/reviews/NNNN-short-name.md` from `docs/security/change-review-template.md` with evidence for every applicable check. No merge with an open Critical or High finding.

## Opening a pull request

- Title: Conventional Commit type (`feat`, `fix`, `perf`, `docs`, `refactor`, `test`, `build`, `ci`, `chore`, `revert`), 72 chars max.
- Body: use `.github/pull_request_template.md`, include `Closes #N`, one `area:*` label, and a milestone (`pr-intake` enforces all three).
- Copy the filled `## Security` section from the template. `security-gate` requires checked boxes and a named review file with no open Critical/High findings.
- CI is owned by `@engrtarun` (`.github/CODEOWNERS`). Do not bypass failing checks or self-merge red PRs.

## Reporting problems

Use the bug report form for reproducible defects. Do **not** open a public issue for a security vulnerability — see [`SECURITY.md`](SECURITY.md) for private reporting. For accessibility barriers, see [`ACCESSIBILITY.md`](ACCESSIBILITY.md).
