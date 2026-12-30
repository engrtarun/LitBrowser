# D-001 Enforcement Matrix

D-001 (locked, 2026-12-31): LIT Browser ships in Blood only. No C, C++, Rust,
JavaScript/Node, Python or other language shims, DLLs, sidecars, or HTML chrome
in the product runtime. See `docs/DECISIONS.md`.

The machine gate is `tools/ci/d001_ban.py`, run by the `d001-ban` CI job on every
pull request and push.

## Which paths may contain which extensions

| Path | Source extensions allowed | Shipped runtime files | Rationale |
| --- | --- | --- | --- |
| `packages/app/**`, `packages/browser/**`, `packages/mcp/**` | `.blood` only | Built `.exe` is produced by CI, never committed | Product code must compile with the pinned Blood toolchain. |
| `packages/engine/**` | **None, ever** | None | Legacy C++ engine is rejected under D-001. Any file under this prefix fails the gate, `.blood` included. |
| `tools/**` | `.py`, `.ps1`, `.yml`, `.json`, ... | None | CI gates, scripts and pinned dependencies live outside the product. |
| `docs/**` | `.md` (code samples in fenced blocks only) | None | Documentation is not compiled or shipped. |
| `.github/**` | `.yml`, `.md` | None | Workflows and templates are CI metadata only. |
| Repository root | `.md`, `.gitattributes`, `.gitignore`, `package.lock`, `workspace.blood`, `lit-browser.exe` (gitignored build output) | `lit-browser.exe` is gitignored and never committed | Root files are project metadata. |

## Forbidden runtime extensions outside `tools/`, `docs/`, `.github/`

`.c .cc .cpp .cxx .h .hh .hpp .rs .js .mjs .cjs .ts .tsx .jsx .py .html .htm
.dll .so .dylib .node`

Any of these paths matching the change set fails `d001-ban`, including `.py`
outside `tools/`, `docs/`, `.github/`.

## Exemptions

- The only exemptions are the path prefixes `tools/`, `docs/`, `.github/`.
- A trailing-file exception for `packages/engine/**` is **not** allowed: that
  prefix returns "forbidden" before any extension check.
- Exemptions are not granted in chat, issues, or code review. Changing this
  matrix requires editing `tools/ci/d001_ban.py` and this file in a reviewed PR.
