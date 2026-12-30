# LIT Browser

A fast, private, agent-ready desktop browser built in [Blood](https://bloodlang.org) with a Firefox-style graphite UI, warm orange accent, local session data, tab sleep/wake, and agent-readable chat history.

## Source of truth

The canonical project is the local workspace at `C:\Users\pocot\LIT-Browser`. This repository mirrors that workspace. Read [`docs/SOURCE_OF_TRUTH.md`](docs/SOURCE_OF_TRUTH.md) before editing code or relying on research. Every agent working on LIT Browser must follow [`AGENTS.md`](AGENTS.md).

## Current workspace

- `packages/browser` - pure browser state core (tabs, protection, LRU reclaim, URL normalization/schemes, search/address resolution) with unit tests.
- `packages/app` - native desktop app shell and UI (Blood UI only): Firefox-style tab strip and toolbar, address bar navigation state, tab sleep/wake/pin, agent tests.
- `packages/mcp` - local MCP bridge for agents (work in progress).
- `docs/ENGINE.md` - WebView2 engine status. Rendering is proven in a standalone Blood spike; production wiring into `packages/app` is the next milestone.
- `C:\Users\pocot\Downloads\lit browser chats` - shared agent chat exports, kept outside the repository.

## Current release

Latest published GitHub release: `v0.2.0` (Windows zip + SHA256SUMS). All releases are produced only by the manual `Release` workflow after `CI` is green on `main`. See [`docs/ci-gates.md`](docs/ci-gates.md).

## Branches

- `main` - active implementation mirrored from the local source-of-truth workspace.
- `source-of-truth` - locked verified research and project truth for all agents. Do not push unverified notes there.
- `research/blood-webview2-poc` - pure-Blood WebView2 COM spike (not merged into `main`).

## Status notes

- The app shell currently switches tabs and state; the embedded page view is still a placeholder card until the engine lands.
- The WebView2 engine spike loads Edge WebView2 in-process from Blood, keeps the controller alive (AddRef in the completed handler), stays alive, and renders a live page (YouTube verified). See [`docs/ENGINE.md`](docs/ENGINE.md).
