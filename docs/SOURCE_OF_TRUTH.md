# LIT Browser — local source of truth

Status as of 2026-12-31 03:30 IST.

## Current state (2026-12-31)

- Latest release: v0.2.0 (Windows zip + SHA256SUMS) via the manual Release workflow.
- Pure-Blood WebView2 engine spike renders a live YouTube homepage in a Blood-owned window (controller AddRef fix). See `docs/ENGINE.md`; research code lives on `research/blood-webview2-poc` (PR #55).
- App shell still shows a placeholder page card until the engine is wired into `packages/app`.
- The agent snapshot below is historical.

## Canonical location

`C:\Users\pocot\LIT-Browser` is the **source of truth** for LIT Browser. If a note, chat, or remote copy disagrees with this local workspace, this workspace wins.

The GitHub repository `https://github.com/engrtarun/LitBrowser` mirrors the local workspace:

- `main` — active implementation (Blood workspace, packages, docs).
- `source-of-truth` — locked branch for verified research, decisions, and project truth. Agents may read it as authoritative; only verified claims go there. Unverified research stays local and must be marked as unverified.

## Related local folders

| Folder | Role | In repo? |
| --- | --- | --- |
| `C:\Users\pocot\LIT-Browser` | Canonical project workspace: `workspace.blood`, `package.lock`, `AGENTS.md`, `packages/browser`, `packages/app`, `packages/mcp` | Yes (source of truth) |
| `C:\Users\pocot\Downloads\lit browser chats` | Shared agent chat exports (`blood-pr.json` and future exports) so local agents can read each other's conversations | No (private/local) |
| `C:\Users\pocot\Videos\rodmap` | Current OpenCode working directory where the two active sessions were started; contains unrelated video-editing work | No |
| `C:\Users\pocot\Downloads\thumbnail idea` | Unrelated video-task assets | No |

There is no `C:\Users\pocot\Videos\LIT-Browser` folder.

## Active agents (snapshot at 2026-12-30 23:56 IST)

1. **build — session `ses_d42bd7b9cffeKmox1EJm6ht0B8` ("blood pr")**: building LIT Browser in `C:\Users\pocot\LIT-Browser` — core state tests, Blood UI shell, MCP/engine integration, repo docs.
2. **plan — session `ses_d37e6c580ffeY31WqEJKz5pX6c` ("Cross-checking lit browser chats plan")**: cross-checking the LIT Browser plan through a 50-question Gemini research pass (BrowserOS session `a461656f`), about 7/50 questions sent at snapshot time.

No other OpenCode top-level sessions were active in the last 15 minutes; older sessions are idle history.

## Locked decisions

- **D-001 Blood only (2026-12-31 01:15 IST):** product runtime is Blood only. No C/C++/Rust/JS/Node/Python shims, DLLs, sidecars, or HTML chrome. `packages/engine` C++ is legacy and must be replaced by a pure-Blood WebView2 engine via `std.ffi`. See `docs/DECISIONS.md`.

## What must stay true

1. Local workspace first; commit to `main`, push, then mirror verified research to `source-of-truth`.
2. Never push unverified claims to the locked `source-of-truth` branch.
3. Do not commit private chats or unrelated video assets.
4. Keep Blood workspace checks (`blood check`) and tests (`blood test`) green before claiming a feature works.
