# Locked decisions

## D-001: Blood only (2026-12-31)

LIT Browser ships in **Blood only**. No C, C++, Rust, JavaScript/Node, Python or other
language shims, DLLs, sidecars, or HTML-chrome apps in the product runtime.

- WebView2 (COM via `std.ffi`) must be driven from Blood.
- The C++ engine in `packages/engine` (`lit_engine.cpp`) is legacy/prototype only. It is
  not accepted as the v0.1 architecture and must be replaced by a pure-Blood engine.
- Earlier plans that proposed an HTML/CSS/JS chrome UI in WebView2 or a Node.js sidecar
  are rejected.
- No agent may record or act on a decision that accepts a C/C++ engine.

Status: locked by user, 2026-12-31 01:15 IST.

### Runtime binary allowlist (2026-12-31)

The shipped runtime folder contains exactly these DLLs beside `lit-browser.exe`:

- `litengine.dll` — the Blood-built WebView2 engine cdylib.
- `WebView2Loader.dll` — Microsoft's loader for the Evergreen WebView2 Runtime.

No other DLL, sidecar or script runtime is allowed in a release artifact. Microsoft Edge WebView2 Runtime itself is a system prerequisite installed outside the app folder.

## D-002: Windows only

LIT Browser targets Windows 10/11. Linux and macOS builds are dropped; documentation and scripts must not advertise them. CI runner labels such as `ubuntu-latest` are not product platform support.
