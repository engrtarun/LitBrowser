# LIT Browser architecture

Status as of 2026-12-31 (0.4.0 local release candidate).

## Components

| Component | Path | Role |
| --- | --- | --- |
| App shell | `packages/app/main.blood` | Blood UI scene and window: unified titlebar, tabs, toolbar, omnibox, internal pages, menus, update pill, runtime probe, fullscreen orchestration. |
| Engine bridge | `packages/app/engine_bridge.blood` | Thin `engine_bridge.blood` on top of `EngineHost`: Win32 helpers, WinINet release fetch, update check, runtime failure dialog, engine FFI wrappers. |
| Browser core | `packages/browser/lib.blood` | Pure state: tabs, pinned tabs, LRU reclaim, URL normalization, scheme allowlist, search-engine resolution. Tests in `lib_tests.blood`. |
| Engine | `packages/engine/lib.blood` | Blood cdylib `litengine.dll`: WebView2 environment/controller, COM handlers, snapshot protocol, titlebar hook, fullscreen and new-window hooks. |
| UI framework | Blood `ui` package | Vendored framework (views, style, kit widgets, WindowHost, native caption hit-testing). |
| Planning DB | `C:\Users\pocot\.opencode\plan\lit-0.4.0-plan.sqlite` | Local-only 0.4.0 todo, theme, decision and release-gate ledger; not shipped. |

## Runtime data flow

1. `main()` creates the window with `ui.Window.open(..., SurfaceMode.Standard { unified_toolbar: true })` and loads `litengine.dll`, probing the WebView2 runtime before creating a controller. Missing runtime or engine shows a native error dialog and exits with code 1.
2. The app resolves `EngineHost.hwnd_for_host` and creates the engine context over a child popup window. The engine receives physical-pixel bounds from `lit_engine_fit` / `resize`; the app reserves the chrome height and hides the popup when an internal page is shown.
3. The app polls an engine snapshot every tick, updates the active tab URL/title/loading/history/fullscreen state, mirrors history changes to tab entries, and routes new-window URLs from `lit_engine_take_new_window` into managed tabs.
4. Internal pages (New Tab, Settings, Downloads, About) are drawn by Blood directly. External web content is the WebView2 child surface. Home button, Alt+Home, Ctrl+T and blank startup all resolve to the internal New Tab page.
5. Fullscreen: F11 / menu / `ContainsFullScreenElementChanged` enter native fullscreen; leaving calls `lit_engine_exit_page_fullscreen` before restoring the previous window rect. A short `fs_exit_wait` guard stops the next tick from re-entering fullscreen while the page exits.

## Data and privacy

- WebView2 user data currently lives in `%LOCALAPPDATA%\LITBrowser\WebView2` (single shared profile; per-profile isolation is future work).
- Back/forward UI state is backed by WebView2 history on the active controller; tabs share that controller in 0.4.0.
- The update pill only reads the latest GitHub release metadata from `https://api.github.com/repos/engrtarun/LitBrowser/releases/latest`. It does not download or run installers.
- No telemetry is collected.

## Build and verification

```powershell
Set-Location packages\engine
blood build --emit cdylib -o ..\..\litengine.dll --release .
Set-Location ..\..
blood build packages/app -o lit-browser.exe --release
blood check .; blood test .
```

Policy gates live in `tools/ci/` and `.github/workflows/ci.yml`.

## Known limits

See `README.md` and `docs/ENGINE.md`. The main structural limit is one WebView2 controller shared by tabs; per-tab controllers, profile isolation, crash recovery, downloads, permissions and session restore remain tracked backlog items.
