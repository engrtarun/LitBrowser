# Third-Party Notices

LIT Browser's own source code is licensed under the MIT License (see `LICENSE`).
That license covers this project's code only, not third-party components.

## Microsoft Edge WebView2

The Windows app renders web content with the Microsoft Edge WebView2 Runtime.

- The WebView2 Runtime is a separate Microsoft product installed on the user's
  machine. It is not bundled in this repository or in the portable ZIP.
- The WebView2 SDK / `WebView2Loader.dll` is governed by Microsoft's WebView2
  SDK license terms, not by this project's MIT license. When fetched at package
  or build time it is never committed to this repository.
