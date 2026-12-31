# WebView2 engine status

Status as of 2026-12-31 (0.4.0 local release candidate). Package: `packages/engine`.

## What the engine does now

`litengine.dll` is a pure-Blood cdylib (`packages/engine/lib.blood`) driven by `packages/app/engine_bridge.blood`.

- Loads `WebView2Loader.dll`, checks the installed Evergreen WebView2 Runtime through `GetAvailableCoreWebView2BrowserVersionString` (`lit_engine_probe`), and reports the version to the app.
- Creates one WebView2 environment/controller on an STA thread and embeds it as a child popup window positioned by `lit_engine_fit` / `lit_engine_resize`.
- Navigates, reloads, stops, and walks back/forward through `lit_engine_navigate`, `lit_engine_reload`, `lit_engine_stop`, `lit_engine_back`, `lit_engine_forward`.
- Captures `NavigationCompleted`, `SourceChanged`, `DocumentTitleChanged`, `HistoryChanged`, `ContainsFullScreenElementChanged`, `ProcessFailed` and `NewWindowRequested` through COM handlers, and exposes state through `lit_engine_snapshot` and `lit_engine_take_new_window`.
- `NewWindowRequested` records the target URL in engine state; the app polls it and opens a managed tab in the same window.
- HTML5 page fullscreen enters native fullscreen; leaving native fullscreen calls `document.exitFullscreen()` through `ICoreWebView2::ExecuteScript` (`lit_engine_exit_page_fullscreen`) so the page cannot trap the window in fullscreen.
- The native unified titlebar hook (`blood_win_set_titlebar`) lets the custom titlebar own caption buttons and drag regions.

## Proven root cause from the original spike (historical)

The controller pointer delivered to `ICoreWebView2CreateCoreWebView2ControllerCompletedHandler.Invoke` is borrowed. Without an explicit `AddRef` on the controller inside the handler, WebView2 destroys the controller after the callback returns. Fix: call `AddRef` on the controller (vtable slot 1) and on the environment before returning.

Other constraints that still hold:

- `CoInitializeEx(0, 2)` must run before environment creation (STA).
- Handler objects must stay alive for the whole session.
- `QueryInterface` rejects unknown IIDs with `E_NOINTERFACE`.
- Bounds are physical pixels relative to the host's client area.

## Not yet done

- Per-tab WebView2 controllers and a shared environment gate (`ENG-13`, `ENG-03`).
- Full navigation/event sync model with tab id + generation, process-crash recovery page and downloads handling.
- Profile-isolated user-data folders and permission prompts.
- Session restore, real tab suspend/resume, 8K/memory baselines.

## Constraints

- D-001: Blood only. Runtime binaries are limited to the Blood-built `litengine.dll` and Microsoft `WebView2Loader.dll`.
- Windows 10/11 only; Linux and macOS builds were dropped.
