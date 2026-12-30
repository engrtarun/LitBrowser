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
