# LIT Browser

A fast, private, agent-ready desktop browser built in [Blood](https://bloodlang.org) with a dark graphite UI, warm orange accent, local session data, tab sleep/wake, and agent-readable chat history.

## Source of truth

The canonical project is the local workspace at `C:\Users\pocot\LIT-Browser`. This repository mirrors that workspace. Read [`docs/SOURCE_OF_TRUTH.md`](docs/SOURCE_OF_TRUTH.md) before editing code or relying on research. Every agent working on LIT Browser must follow [`AGENTS.md`](AGENTS.md).

## Current workspace

- `packages/browser` — pure browser state core (tabs, protection, LRU reclaim, URL normalization, JSON export) with unit tests.
- `packages/app` — native desktop app shell and UI (Blood UI). Work in progress.
- `packages/mcp` — local MCP bridge for agents (work in progress).
- `C:\Users\pocot\Downloads\lit browser chats` — shared agent chat exports, kept outside the repository.

## Branches

- `main` — active implementation mirrored from the local source-of-truth workspace.
- `source-of-truth` — locked verified research and project truth for all agents. Do not push unverified notes there.
