# Verified LIT Browser findings

Status as of 2026-12-31 01:00 IST. Only claims backed by a probe, log, or screenshot
belong here. Raw research chats stay local in this folder; sourced external advice
is listed separately and marked unverified in code.

## Probed and verified

### 1. Blood exposes the native window handle to FFI

- `blood_win_hwnd_for_host(host: u64) -> u64` (exported from Blood's `ui` package)
  returns a valid top-level HWND for `ui.Window.open`'s `sh.host_handle()`.
- Probe: `lit.exe` called it and passed the result to `lit_engine_start`; engine log
  showed `started parent=... inset=118` and the WebView2 controller attached.

### 2. WebView2 child-HWND hosting is hidden under Blood's swapchain

- Probe: with the WebView2 controller created inside a `WS_CHILD` slot, the engine
  log showed `controller ready` and `navigation completed ok=1 status=0`.
- Enumeration showed the WebView2 windows visible at the content rect, but the
  screenshot showed only Blood's dark background there. Cause: Blood's
  DirectComposition/D3D12 swapchain composites above Win32 child HWNDs.
- Toolchain: WebView2 SDK `Microsoft.Web.WebView2` 1.0.4443.33; MSVC 2022
  (`vcvars64.bat`); static loader `WebView2LoaderStatic.lib`.

### 3. Owned top-level popup renders the page (v0.1 workaround)

- Probe: the `LitWebViewHost` slot was changed to `WS_POPUP | WS_CLIPCHILDREN |
  WS_CLIPSIBLINGS` with `WS_EX_TOOLWINDOW`, owner = Blood HWND, positioned in screen
  coordinates over the content rect and resynced on
  `WM_SIZE`/`WM_MOVE`/`WM_SHOWWINDOW`/`WM_WINDOWPOSCHANGED`/`WM_DPICHANGED`.
- Engine log: `started parent=... child=... inset=118`, `controller ready`,
  `navigation completed ok=1 status=0`.
- Screenshot `lit-shot-3.png` (local temp) showed the Blood toolbar on top and the
  live Google page in the content area.
- Close probe: closing the Blood window logged `closing engine`; `lit.exe` exited.
- Build probe: `blood build` in `packages/app` succeeded (`ok: built lit.main ->
  lit.exe`); resize call on the window did not crash.

## External advice (research, not yet verified in code)

- Perplexity (Free plan, 2026-12-31): for a DirectComposition/D3D12 app,
  `CoreWebView2CompositionController` is the correct long-term host; owned popup is
  a stopgap with focus/z-order/resize/DPI risks. Session:
  <https://www.perplexity.ai/session/be763dcb-ccba-4fe0-829b-369d89c7a540>.
- ChatGPT (Free plan, 2026-12-30/31): gave startup order, C ABI/event queue design,
  COM lifetime rules, six traps, and an 8-step implementation order. Raw answer
  copies are kept local in this folder (`chatgpt-01-webview2-plan.md`,
  `chatgpt-02-blood-engine-integration.md`). They are local reference, not
  verified truth until probed.
- Perplexity raw copy: local `perplexity-01-webview2-embedding.md`.

## Known gaps and next work

1. Replace/evaluate popup stopgap with `CoreWebView2CompositionController` for real
   v0.1 if Blood overlays, focus routing, or DPI behavior break.
2. Wire tabs to real controllers (currently one shared controller; New Tab only
   navigates it). Implement visibility switching, suspend/resume, discard.
3. Test Go button, title/URL sync back into Blood state, resize/DPI at 100/125/150%,
   minimize/restore, and keyboard shortcuts (Ctrl+L, Ctrl+T, Ctrl+W).
4. Perplexity + ChatGPT research updates for agents: raw chats stay local in
   `C:\Users\pocot\Downloads\lit browser chats` (via `tools/chat_sync.py`); verified
   findings must land here and on the `source-of-truth` branch.
