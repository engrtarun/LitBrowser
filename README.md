# LIT Browser

A fast, private, agent-ready Windows desktop browser built in Blood with a Firefox-style graphite UI, warm orange accent, local session data, and an in-process WebView2 engine.

## Source of truth

The canonical project is the local workspace at `C:\Users\pocot\LIT-Browser`. This repository mirrors that workspace. Read [`docs/SOURCE_OF_TRUTH.md`](docs/SOURCE_OF_TRUTH.md) before editing code or relying on research. Every agent working on LIT Browser must follow [`AGENTS.md`](AGENTS.md).

## Current version

- Local version: `0.4.0` (release candidate, Windows 10/11).
- Latest published GitHub release: `v0.3.3` until the 0.4.0 release workflow is run. Releases are produced only by the manual `Release` workflow after `CI` is green on `main`. See [`docs/ci-gates.md`](docs/ci-gates.md).

## Architecture

- `packages/app` — native Blood desktop shell, unified custom titlebar, tabs, toolbar and omnibox, internal New Tab / Settings / Downloads / About pages, update pill, and the WebView2 runtime probe.
- `packages/browser` — pure browser state core: tabs, protection, LRU reclaim, URL normalization and scheme allowlist, search-engine resolution, with unit tests.
- `packages/engine` — pure-Blood WebView2 engine (`litengine.dll` cdylib): COM embedding through `std.ffi`, navigation, popup content host, fit/DPI bounds, native titlebar hook, fullscreen and new-window handling.
- `packages/app/engine_bridge.blood` — thin FFI bridge between the shell and `litengine.dll`.
- `docs/architecture.md` — component map, data flow, runtime files and known limits.
- `docs/ENGINE.md` — WebView2 engine status and constraints.
- `docs/DECISIONS.md` — locked decisions, including the D-001 Blood-only rule and its two-DLL allowlist.

## Runtime files

- `lit-browser.exe` — application shell.
- `litengine.dll` — Blood-built WebView2 engine.
- `WebView2Loader.dll` — Microsoft loader, copied from the Evergreen runtime and required beside the exe.
- WebView2 user data: `%LOCALAPPDATA%\LITBrowser\WebView2`.
- Installed app copy: `%LOCALAPPDATA%\Programs\LitBrowser`.

## Build and test

Run from `C:\Users\pocot\LIT-Browser` with Blood installed:

```powershell
# engine
Set-Location packages\engine
blood build --emit cdylib -o ..\..\litengine.dll --release .

# app
Set-Location ..\..
blood build packages/app -o lit-browser.exe --release

# checks and tests
blood check .; blood test .
```

`CI` also runs the repository's Python policy gates (`d001_ban.py`, `forbidden_assets.py`, `security_gate.py`, and related scripts) on Windows and Ubuntu runners.

## Known limitations in 0.4.0

- All tabs share one WebView2 controller; the engine mirrors the active tab URL and history live, but tabs are not independently isolated WebView controllers yet. Per-tab controller architecture (ENG-13), per-profile user-data isolation, process-crash recovery, session restore and downloads UI are tracked for later milestones.
- Startup checks the installed WebView2 runtime and blocks with an actionable dialog when it is missing or incompatible. The check validates presence, not a pin-point minimum API version.
- Theme choice is kept in memory for the running window.
- 8K YouTube and long-running memory baselines are not measured yet.

## Branches

- `main` — active implementation mirrored from the local source-of-truth workspace.
- `source-of-truth` — locked verified research and project truth for all agents. Do not push unverified notes there.
