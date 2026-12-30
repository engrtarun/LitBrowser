# Chat Sync

Every OpenCode chat is mirrored into `C:\Users\pocot\Downloads\lit browser chats` by
`tools/chat_sync.py` so any agent can read the latest state of every other agent.

## What the script writes

- `sessions/<session-id>.json` — full transcript (user + assistant text messages).
- `sessions/<session-id>.md` — same transcript in Markdown.
- `INDEX.md` — one entry per session with last user message and last assistant message.
- `.sync_state.json` — content hashes used to skip unchanged sessions.

The script opens `%USERPROFILE%\.local\share\opencode\opencode.db` read-only. It never
edits the database and never deletes exported files.

## Automation

Windows Task Scheduler runs the sync every 2 minutes:

```
schtasks /Query /TN "LIT-Browser Chat Sync"
```

Recreate the task from an elevated or normal shell:

```
schtasks /Create /SC MINUTE /MO 2 /TN "LIT-Browser Chat Sync" /TR '"C:\Users\pocot\AppData\Local\Programs\Python\Python314\pythonw.exe" "C:\Users\pocot\LIT-Browser\tools\chat_sync.py"' /F
```

Manual run:

```
python C:\Users\pocot\LIT-Browser\tools\chat_sync.py
```

## Agent rule

Before starting work on LIT Browser, read
`C:\Users\pocot\Downloads\lit browser chats\INDEX.md` to see what the other agents
last reported. After finishing a unit of work, answer with the final status so the
next sync carries it to every other agent.
