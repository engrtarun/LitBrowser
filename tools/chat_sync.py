#!/usr/bin/env python3
"""Export OpenCode sessions into the shared LIT Browser chat folder.

Reads the local OpenCode SQLite database (read-only), writes one JSON + one
Markdown transcript per session, and a single INDEX.md that every agent can
read to see the latest state of every chat.

Idempotent: files are rewritten only when a session's content hash changes.
Run it manually or from Windows Task Scheduler (see docs/CHAT_SYNC.md).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
import tempfile

DB_PATH = os.environ.get(
    "LIT_OPENCODE_DB",
    os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode.db"),
)
OUT_DIR = os.environ.get(
    "LIT_CHAT_DIR", os.path.join(os.path.expanduser("~"), "Downloads", "lit browser chats")
)
STATE_NAME = ".sync_state.json"
LIT_RE = ("lit browser", "lit-browser", "litbrowser")


def conn() -> sqlite3.Connection:
    uri = "file:" + DB_PATH.replace("\\", "/") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def to_local(ms: int | None) -> str:
    if not ms:
        return ""
    return dt.datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")


def text_parts(c: sqlite3.Connection, message_id: str) -> str:
    rows = c.execute(
        "select data from session_part where message_id=? and type='text' order by ordinal",
        (message_id,),
    ).fetchall()
    out = []
    for (raw,) in rows:
        try:
            d = json.loads(raw)
        except Exception:
            continue
        t = d.get("text")
        if isinstance(t, str) and t.strip():
            out.append(t.strip())
    return "\n\n".join(out)


def session_messages(c: sqlite3.Connection, sid: str) -> list[dict]:
    rows = c.execute(
        "select id, type, seq, time_created, data from session_message "
        "where session_id=? and type in ('user','assistant') order by seq, time_created",
        (sid,),
    ).fetchall()
    msgs = []
    for mid, mtype, _seq, created, raw in rows:
        try:
            data = json.loads(raw)
        except Exception:
            data = {}
        if mtype == "user":
            text = data.get("text") or data.get("content") or ""
            if isinstance(text, list):
                text = "\n".join(
                    p.get("text", "") for p in text if isinstance(p, dict)
                )
        else:
            text = text_parts(c, mid)
        text = (text or "").strip()
        if not text:
            continue
        msgs.append({"role": mtype, "time": to_local(created), "text": text})
    return msgs


def build_session(c: sqlite3.Connection, row: sqlite3.Row) -> dict:
    sid = row["id"]
    msgs = session_messages(c, sid)
    model = None
    try:
        m = json.loads(row["model"] or "{}")
        model = m.get("id")
    except Exception:
        pass
    return {
        "id": sid,
        "title": row["title"] or "(untitled)",
        "directory": row["directory"] or "",
        "agent": row["agent"],
        "model": model,
        "created": to_local(row["time_created"]),
        "updated": to_local(row["time_updated"]),
        "messageCount": len(msgs),
        "messages": msgs,
    }


def write_if_changed(path: str, content: str) -> bool:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                if f.read() == content:
                    return False
        except Exception:
            pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return True


def snippet(text: str, n: int = 160) -> str:
    s = " ".join(text.split())
    return s[:n] + ("…" if len(s) > n else "")


def transcript_md(sess: dict) -> str:
    lines = [
        f"# {sess['title']}",
        "",
        f"- id: `{sess['id']}`",
        f"- directory: `{sess['directory']}`",
        f"- agent: `{sess['agent']}` · model: `{sess['model']}`",
        f"- created: {sess['created']} · updated: {sess['updated']}",
        f"- messages: {sess['messageCount']}",
        "",
    ]
    for m in sess["messages"]:
        who = "USER" if m["role"] == "user" else "ASSISTANT"
        lines += [f"## {who} — {m['time']}", "", m["text"], ""]
    return "\n".join(lines)


def is_lit(sess: dict) -> bool:
    hay = " ".join([sess["title"], sess["directory"]]).lower()
    return any(k in hay for k in LIT_RE)


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    sessions_dir = os.path.join(OUT_DIR, "sessions")
    os.makedirs(sessions_dir, exist_ok=True)
    c = conn()
    c.row_factory = sqlite3.Row
    rows = c.execute(
        "select id, title, directory, agent, model, time_created, time_updated "
        "from session_v2 order by time_updated desc"
    ).fetchall()
    changed = 0
    sessions: list[dict] = []
    state_file = os.path.join(OUT_DIR, STATE_NAME)
    try:
        state = json.load(open(state_file, encoding="utf-8"))
    except Exception:
        state = {}
    for row in rows:
        sess = build_session(c, row)
        body = json.dumps(sess, ensure_ascii=False, indent=1)
        digest = hashlib.sha1(body.encode("utf-8")).hexdigest()
        jpath = os.path.join(sessions_dir, sess["id"] + ".json")
        mpath = os.path.join(sessions_dir, sess["id"] + ".md")
        if state.get(sess["id"]) != digest:
            write_if_changed(jpath, body)
            write_if_changed(mpath, transcript_md(sess))
            state[sess["id"]] = digest
            changed += 1
        sessions.append(sess)
    if changed:
        write_if_changed(state_file, json.dumps(state, indent=1, sort_keys=True))

    # Index (rebuilt every run; cheap).
    lines = [
        "# LIT Browser shared chats",
        "",
        "Auto-generated by `tools/chat_sync.py` from the local OpenCode database. Do not edit by hand.",
        f"Last sync: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · sessions: {len(sessions)} · changed this run: {changed}",
        "",
        "## LIT Browser chats",
        "",
    ]

    def block(items: list[dict]) -> list[str]:
        out = []
        for s in items:
            last_u = next((m["text"] for m in reversed(s["messages"]) if m["role"] == "user"), "")
            last_a = next((m["text"] for m in reversed(s["messages"]) if m["role"] == "assistant"), "")
            out += [
                f"### [{s['title']}](sessions/{s['id']}.md)",
                f"- `{s['id']}` · {s['agent']} · updated {s['updated']} · {s['messageCount']} msgs",
                f"- last user: {snippet(last_u)}",
                f"- last assistant: {snippet(last_a)}",
                "",
            ]
        return out

    lit = [s for s in sessions if is_lit(s)]
    rest = [s for s in sessions if not is_lit(s)]
    if not lit:
        lines += ["_No LIT Browser sessions matched yet._", ""]
    lines += block(lit)
    lines += ["## Other chats", ""]
    lines += block(rest)
    write_if_changed(os.path.join(OUT_DIR, "INDEX.md"), "\n".join(lines))
    print(f"chat_sync: {len(sessions)} sessions, {changed} updated -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
