# Forbidden Assets & Chat Artifacts Baseline

Gate: `tools/ci/forbidden_assets.py`, run by the `forbidden-chats-assets` CI job.
The gate flags:

- private chat/asset names: `INDEX.md`, `.sync_state.json`, or any path under
  `sessions/`, `shots/`, `thumbnails/`
- extensions outside `tools/`, `docs/`, `.github/`:
  `.png .jpg .jpeg .gif .webp .bmp .mp4 .mov .mkv .webm .mp3 .wav .flac
  .zip .7z .rar .exe .msi .db .sqlite .jsonl`
- anything over `512 * 1024` bytes outside the allowlist

## Full-history audit (2026-12-31)

Audited every path ever present in any local/remote branch history, not only
the current change set:

```text
git log --all --format= --name-only | sort -u > histpaths.txt   # 55 unique paths
python tools/ci/forbidden_assets.py $(cat histpaths.txt)
# -> forbidden-chats-assets OK (55 files checked)
```

The full history contains no forbidden chat artifacts, screenshots, videos,
archives or binaries. `packages/engine/*` legacy files appear only in older
history and are handled by the separate D-001 gate.

## Allowlist

| Path | Reason | Review |
| --- | --- | --- |
| `tools/deps/webview2/webview2.zip` | Pinned WebView2 loader dependency (not used by current Blood packages; reserved for the engine work) | Manual review required before adding |

No other allowlist entries exist. Any new binary dependency needs a reviewed
edit to `HARDCODED_ALLOW` in `tools/ci/forbidden_assets.py` first.

## Known gap

`MAX_BYTES` is defined in `tools/ci/forbidden_assets.py` but not enforced by
the script yet (size cap is only enforced by review for now).
