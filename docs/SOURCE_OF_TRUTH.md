# LIT Browser - local source of truth

Status as of 2026-12-31 (0.4.0 local release candidate).

## Current state

- Local app version: `0.4.0`, Windows 10/11 desktop shell plus pure-Blood WebView2 engine (`packages/app`, `packages/browser`, `packages/engine`).
- Latest published GitHub release: `v0.3.3` until the manual 0.4.0 release is run.
- `packages/app` hosts the live WebView2 surface through `litengine.dll`; the placeholder shell text that used to live in this file is historical.
- The engine is wired into the app, including native unified titlebar, fullscreen handling, new-window-to-tab routing, runtime probe, and update pill. See `docs/ENGINE.md` and `docs/architecture.md`.
- `source-of-truth` contains locked verified research and decisions. Unverified research stays local and must be marked as unverified.

## Canonical location

`C:\Users\pocot\LIT-Browser` is the **source of truth** for LIT Browser. If a note, chat, or remote copy disagrees with this local workspace, this workspace wins.

The GitHub repository `https://github.com/engrtarun/LitBrowser` mirrors the local workspace:

- `main` - active implementation (Blood workspace, packages, docs).
- `source-of-truth` - locked branch for verified research, decisions, and project truth. Agents may read it as authoritative; only verified claims go there.

## Related local folders

| Folder | Role | In repo? |
| --- | --- | --- |
| `C:\Users\pocot\LIT-Browser` | Canonical project workspace | Yes |
| `C:\Users\pocot\Downloads\lit browser chats` | Shared agent chat exports | No (private/local) |
| `C:\Users\pocot\.opencode\plan\lit-0.4.0-plan.sqlite` | Local 0.4.0 planning and audit DB | No |

## Locked decisions

- **D-001 Blood only:** product runtime is Blood only. No C/C++/Rust/JS/Node/Python shims, sidecars, or HTML chrome.
- **D-001 runtime allowlist:** the only runtime binaries beside the app are the Blood-built `litengine.dll` and Microsoft's `WebView2Loader.dll`, which is required to load the Evergreen WebView2 runtime. `tools/ci/d001_ban.py` enforces the ban on other binaries.
- **Windows only:** Linux and macOS builds are not supported.

## What must stay true

1. Local workspace first; commit to `main`, push, then mirror verified research to `source-of-truth`.
2. Never push unverified claims to the locked `source-of-truth` branch.
3. Do not commit private chats or unrelated video assets.
4. Keep Blood workspace checks (`blood check`) and tests (`blood test`) green before claiming a feature works.
