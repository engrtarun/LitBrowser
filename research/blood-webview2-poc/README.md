# Pure-Blood WebView2 engine proof-of-life

Status: research spike, 2026-12-31. No C++ in the engine path. Blood compiles to a
cdylib (`litengine.dll`) that loads WebView2Loader.dll with `LoadLibraryA`, calls
`CreateCoreWebView2EnvironmentWithOptions` through an `@indirect` extern, and
answers WebView2 COM callbacks (`QueryInterface`/`AddRef`/`Release`/`Invoke`) with
`@export` functions. Host-side lives in Blood too (Win32 window + message pump).

## Result (verified)

On a real STA thread (`CoInitializeEx(0, 2)` before creation), x64 Windows,
Evergreen WebView2 runtime installed:

1. `CreateCoreWebView2EnvironmentWithOptions` returned `S_OK`.
2. Environment completed handler fired; `CreateCoreWebView2Controller` returned `S_OK`.
3. Controller completed handler fired; `AddRef` on controller and environment,
   `put_IsVisible(1)`, `put_Bounds`, `get_CoreWebView2` and `Navigate` all returned `S_OK`.
4. Child windows exist (`Chrome_WidgetWin_0`, `Chrome_WidgetWin_1`,
   `Chrome_RenderWidgetHostHWND`, `Intermediate D3D Window`), `msedgewebview2.exe`
   stays alive (7 processes), and **`https://www.youtube.com` renders in the window**
   (homepage header, search bar, feed card; screenshot `spike3-v9.png`).

## Root cause of the earlier blank/exit

The controller pointer passed to `ICoreWebView2CreateCoreWebView2ControllerCompletedHandler.Invoke`
is borrowed. Without `AddRef` (vtable slot 1) inside the handler, WebView2 destroys
the controller when the callback returns: the child window vanishes, the browser
process exits, and the surface stays blank. `AddRef` on the controller (and the
environment) in the completed handlers fixes it.

Other fixes needed for the live render:

- `CoInitializeEx(0, 2)` (STA) before environment creation.
- `QueryInterface` must reject unknown IIDs with `E_NOINTERFACE` (not return `this`).
- URL must be UTF-16; write to a fixed buffer (not the scratch `udata` area).
- Host must pump Win32 messages continuously on the creating thread.

## Layout

- `engine/` - Blood cdylib (package `litengine`). `lib.blood` holds the state
  machine, vtable thunks and WebView2 callbacks (plus probe exports used by the spike).
- `host/` - Blood exe (package `spike2host`) that creates a Win32 window, resolves the
  engine exports, owns the state memory and pumps Win32 messages.

Not committed: `WebView2Loader.dll` (x64 binary; ship from the Evergreen runtime or
bundle it). Absolute paths inside `host/main.blood` and `engine/lib.blood` point at
the spike machine's temp dirs and need replacing before reuse.

## Reproduce

```powershell
# engine (from engine/)
blood build --emit cdylib -o litengine.dll --release .

# host (from host/, after pointing paths at litengine.dll + WebView2Loader.dll)
blood build . -o spike2host.exe
```

## Hard-won Blood lessons

- `c"..."` literals are ANSI bytes, not UTF-16. Use `LoadLibraryA`/c literals for
  paths; widen to UTF-16 manually (`widen_ascii`) for `*W` APIs.
- `@indirect fn op(fp: u64, ...)` must declare `fp` as its first parameter. Omit it
  and Blood jumps to your first real argument (crash `pc == hwnd`).
- `let` inside a `provide` block shadows outer locals. A shadowed `let st` made the
  engine write its own allocation while host read another (addresses differed by
  exactly 0x10000). Use distinct names.
- `@export("name")` functions in an exe are not discoverable via `GetProcAddress`
  on the exe; in a cdylib they are (get module via `GetModuleHandleA("x.dll")`).
- Method-call `.addRef()` on `extern state` allocates and builds a vtable with
  one thunk per method. Cannot mutate/vtable-swap state fields afterwards.
- `return` from inside a `provide` block is suspect for non-unit returns; return
  the value outside. Raw `Ptr`/`MutPtr` reads/writes work once `std.Unsafe` is in
  scope. `provide` does not inherit from outer scopes.
- `dbg(...)` output only appears with `--dev` builds. `dbg` in release triggers
  warning `dbg_in_release` and is stripped.

## WebView2 vtables used (x64)

Base IUnknown = 24 bytes (QI +0, AddRef +8, Release +16). Offsets below are from
the interface start.

- Environment: `CreateCoreWebView2Controller` +24.
- Environment completed handler: QI +0, AddRef +8, Release +16, Invoke +24.
- Controller: `AddRef` +8, `put_IsVisible` +32, `put_Bounds` +48, `get_CoreWebView2` +200.
- WebView2: `Navigate` +40, `get_Source` +32, `add_NavigationCompleted` +136.
- CreateCoreWebView2EnvironmentWithOptions exported by
  `WebView2Loader.dll` (x64), signature `(PCWSTR, PCWSTR, opts, handler)`.
- Handler IIDs: environment completed `4e8a3389-c9d8-4bd2-b6b5-124fee6cc14d`,
  controller completed `6c4819f3-c9b7-4260-8127-c9f5bde7f68c`.
- `RECT` is four i32: left, top, right, bottom.

## Remaining work

- Move the live engine into `packages/engine`, remove probe exports/hardcoded paths.
- Wire into `packages/app`: get host HWND via `sh.host_handle()` +
  `blood_win_hwnd_for_host`, place WebView below the browser chrome, drive navigation
  from the address bar, handle resize and per-tab controllers.
- Package `WebView2Loader.dll` with the release zip.
