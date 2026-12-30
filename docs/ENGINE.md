# WebView2 engine status

Status as of 2026-12-31 03:25 IST. Owner issue: #58 (engine spike).

## What is proven

A pure-Blood WebView2 host (no C/C++ engine, no sidecar; COM driven through `std.ffi` / `@indirect` vtable calls) now renders a live page inside a Blood-owned window:

- `CreateCoreWebView2EnvironmentWithOptions` completes on an STA thread (`CoInitializeEx(0, 2)` before creation).
- `CreateCoreWebView2Controller` completes; `get_CoreWebView2`, `put_IsVisible(1)`, `put_Bounds(0,0,900,600)` and `Navigate` all return `S_OK`.
- `msedgewebview2.exe` stays alive, child windows exist (`Chrome_WidgetWin_0`, `Chrome_WidgetWin_1`, `Chrome_RenderWidgetHostHWND`), and `https://www.youtube.com` renders in the window.

## Root cause of the blank/crashing spike

The controller pointer delivered to `ICoreWebView2CreateCoreWebView2ControllerCompletedHandler.Invoke` is borrowed. Without an explicit `AddRef` on the controller inside the handler, WebView2 destroys the controller after the callback returns: the child window disappears, the browser process exits, and the surface stays blank. Fix: call `AddRef` on the controller (vtable slot 1) and on the environment before returning. Also:

- `CoInitializeEx(0, 2)` must run before environment creation (STA).
- Handler objects must stay alive for the whole session; never free them.
- `QueryInterface` rejects unknown IIDs with `E_NOINTERFACE` instead of returning `this`.
- Native bounds use the window rectangle, not the inner UI layout area.

## Evidence (local machine, 2026-12-31)

- Temp spike dirs (outside repo, not committed): `%TEMP%\opencode\spike2\lib.blood`, `%TEMP%\opencode\spike3host\main.blood`.
- `litengine.dll` built with `blood build --emit cdylib -o litengine.dll --release .`.
- Host logs: stage 13, env/ctrl/wv non-null, `r=0,0,0` (`S_OK`); WebView2 processes alive after 7s; screenshot `spike3-v9.png` shows the YouTube homepage.

## Not yet done

- Ship the engine package inside the repo (`packages/engine` in Blood) and wire it into `packages/app` so toolbar/navigation drives the real WebView2 surface.
- Per-tab webviews for multi-tab; close/cleanup path; navigation events; download/permission handling.
- The existing app shell still shows the placeholder card for page content until that integration lands.

## Constraints

- D-001: Blood only. No C/C++ engine, JS/Node sidecar, or HTML chrome.
- WebView2 runtime is preinstalled Edge on Windows; the loader (`WebView2Loader.dll`) must be resolved from the runtime or loaded via `LoadLibraryA`.
