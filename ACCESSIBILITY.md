# Accessibility statement — LIT Browser

LIT Browser is committed to making its desktop interface usable by everyone, including people who use screen readers, keyboard-only navigation, high-contrast themes, and Windows accessibility settings.

## Supported environments

- Windows 10 and Windows 11 (x64), with the Blood-native UI shell and WebView2 runtime.
- Display scaling (DPI) from 100% to 200%.
- Windows high-contrast themes and system font settings, where supported by the UI toolkit.
- Keyboard input via the standard Windows focus model; web content accessibility is governed by the browser engine and each site.

## Current state and known limitations

LIT Browser is early-stage software (`0.0.x`). Known limitations today:

- Full keyboard shortcuts for tab and address-bar navigation are still in progress (tracked in issue #31).
- Screen-reader announcements for tab list changes, tab sleep/wake state, and navigation status have not been audited with a screen reader yet.
- High-contrast theme verification and contrast-ratio measurement of the graphite UI and orange accent are pending.
- Web content accessibility depends on the WebView2 runtime and on the individual website; LIT Browser does not modify page semantics.
- The embedded page view is positioned over the Blood shell content area; focus handoff between the shell and page content is still being refined.

## Feedback and reporting barriers

If you hit an accessibility barrier, please report it so it can be tracked and fixed:

- Open an issue using the bug report form at <https://github.com/engrtarun/LitBrowser/issues/new/choose> with the `accessibility` label, or
- Email the maintainer at **engr.tarundilwal@gmail.com**.

Include your Windows version, display scaling, assistive technology used, steps to reproduce, and the expected behavior. Do not include private browsing data or screenshots of sensitive content. We aim to acknowledge reports within a few days and prioritize barriers that block core browsing tasks.
