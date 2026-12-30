# LIT Browser windows engine (WebView2 host)

This folder builds `lit_engine.dll`, the Windows WebView2 host for the Blood app.
`packages/app/package.blood` links against it through Blood FFI.

## Dependency

- NuGet package `Microsoft.Web.WebView2` version `1.0.4443.33`, extracted to
  `tools/deps/webview2/pkg` (git-ignored, about 60 MB). Download it again from
  <https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.4443.33> and extract
  the `.nupkg` as a zip into that folder.
- Visual Studio 2022 C++ build tools (`vcvars64.bat`) and the WebView2 Evergreen
  Runtime installed on Windows.

## Build

Run from this directory:

```
cmd /c build.bat
```

Then copy the outputs into the app:

```
copy /Y lit_engine.dll ..\app\lit_engine.dll
copy /Y lit_engine.lib ..\app\engine\lit_engine.lib
```

`blood build` from `packages\app` then produces `packages\app\lit.exe`.

## Runtime files

- WebView2 user data: `%LOCALAPPDATA%\LIT-Browser\WebView2`
- Probe log: `%LOCALAPPDATA%\LIT-Browser\logs\engine.log`

## v0.1 hosting design and limitation

Blood renders its window with a DirectComposition/D3D12 swapchain. That surface
composites over ordinary Win32 child windows, so a child-HWND WebView2 controller
navigates but stays invisible. The current workaround creates the `LitWebViewHost`
slot as an owned top-level `WS_POPUP` window (`WS_EX_TOOLWINDOW`, owner = Blood
HWND), positioned in screen coordinates over the content rectangle and resynced on
move, resize, show, and DPI messages. It hides while the owner is minimized.

Tradeoffs of this stopgap: Blood overlays/menus cannot draw above the popup, focus
is split between two top-level windows, and live resize can show lag/tearing. The
long-term recommendation from research is `CoreWebView2CompositionController`
integrated with Blood's compositor; see `docs/research/VERIFIED.md`.
