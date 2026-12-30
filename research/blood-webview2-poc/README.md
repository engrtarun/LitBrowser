# Pure-Blood WebView2 engine proof-of-life

Status: research spike, 2026-12-31. No C++ in the engine path. Blood compiles to a
cdylib (`litengine.dll`) that loads WebView2Loader.dll with `LoadLibraryA`, calls
`CreateCoreWebView2EnvironmentWithOptions` through an `@indirect` extern, and
answers WebView2 COM callbacks (`QueryInterface`/`AddRef`/`Release`/`Invoke`) with
`@export` functions. Host-side lives in Blood too (`ui.Window.open` + message pump).

## Result

On a real `ui.Window` HWND (x64, Windows, Evergreen WebView2 runtime installed):

1. `CreateCoreWebView2EnvironmentWithOptions` returned `S_OK`.
2. Environment completed handler fired; `CreateCoreWebView2Controller` returned `S_OK`.
3. Controller completed handler fired; `put_IsVisible(1)`, `put_Bounds(rect)` and
   `get_CoreWebView2` all returned `S_OK`.
4. `Navigate("https://example.com")` was called and returned `S_OK`.
   State machine observed: `stage 6 -> 13`, `hr 0`, stable for 10 s.

Not yet verified: painted page pixels / navigation completion / DPI / resize /
per-tab controllers. Those are the next step, not covered by this spike.

## Layout

- `engine/` - Blood cdylib (package `litengine`). `lib.blood` holds the state
  machine, vtable thunks and WebView2 callbacks.
- `host/` - Blood exe (package `spike2host`) that opens a `ui.Window`, resolves the
  engine exports, owns the state memory and pumps Win32 messages.

Not committed: `WebView2Loader.dll` (copy the x64 binary from the
`webview2-com-sys` crate or ship the Evergreen bootstrapper later). Paths inside
`host/main.blood` and `engine/lib.blood` are absolute to the spike machine and
need replacing before reuse.

## Reproduce

```powershell
# engine
cd engine
blood build --dev --emit cdylib -o litengine.dll
# host (expects ../engine/litengine.dll next to it, see README notes)
cd ..\host
blood run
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
- `dbg(...)` output only appears with `--dev` builds.

## WebView2 vtables used (x64)

Base IUnknown = 24 bytes. Offsets below are from the interface start.

- Environment: `CreateCoreWebView2Controller` +24.
- Controller: `put_IsVisible` +32, `put_Bounds` +48, `get_CoreWebView2` +200.
- WebView2: `Navigate` +40, `get_Source` +32, `add_NavigationCompleted` +136.
- CreateCoreWebView2EnvironmentWithOptions exported by
  `WebView2Loader.dll` (x64), signature `(PCWSTR, PCWSTR, opts, handler)`.
- Handler IIDs: environment completed `4e8a3389-c9d8-4bd2-b6b5-124fee6cc14d`,
  controller completed `6c4819f3-c9b7-4260-8127-c9f5bde7f68c`.
- `RECT` is four i32: left, top, right, bottom.
