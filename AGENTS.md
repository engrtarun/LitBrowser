This is a Blood workspace (`workspace.blood` lists member packages).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

## LIT Browser agent contract

Every agent must read `docs/SOURCE_OF_TRUTH.md` before touching this project.

- **Canonical local folder:** `C:\Users\pocot\LIT-Browser` is the source of truth for code, configuration, and project docs.
- **Repository mirror:** `https://github.com/engrtarun/LitBrowser` (`main` for implementation, `source-of-truth` branch for locked verified research and project truth).
- **Unverified research:** keep it local. Verified findings go to the `source-of-truth` branch with a source or probe note.
- **Agent chats:** saved in `C:\Users\pocot\Downloads\lit browser chats` so other local agents can read them. Do not commit chat exports.
- **Do not confuse folders:** `C:\Users\pocot\Videos\rodmap` is only the current OpenCode launch directory, and `C:\Users\pocot\Downloads\thumbnail idea` belongs to an unrelated video task.
- **Scope:** work only on LIT Browser unless the user explicitly redirects you.
- **Blood only (locked 2026-12-31, see `docs/DECISIONS.md`):** the product runtime is Blood only. No C/C++/Rust/JS/Node/Python shims, DLLs, sidecars, or HTML chrome. `packages/engine` C++ is legacy and must be replaced by a pure-Blood WebView2 engine via `std.ffi`. Never record or act on a decision that accepts a C/C++ engine.

## Contribution and pause protocol (2026-12-31)

- **No direct pushes to `main`.** Open a PR; the 5 required checks (`blood-check`, `blood-test`, `d001-ban`, `forbidden-chats-assets`, `pr-hygiene`) must be green before squash-merge. Squash only, branch deleted on merge.
- **CI files are owned by `@engrtarun`** (`.github/CODEOWNERS`). Do not add, rename or delete a workflow job without updating `docs/ci-gates.md` in the same PR.
- **Pausing a running session:** this file is only read at session start, so a live session will not see a notice added later. The in-band signal is an issue or PR comment that mentions the session. Before enabling `enforce_admins` on `main`, every agent session working in this repo must be paused by its owner.
- **One decision maker:** architecture and policy decisions go to the DeepSeek brain chat; agents execute only. Never record a decision in `docs/DECISIONS.md` that the brain has not confirmed.
- **Chats are not code:** exports stay in `C:\Users\pocot\Downloads\lit browser chats` and are never committed (`tools/ci/forbidden_assets.py` enforces this).
