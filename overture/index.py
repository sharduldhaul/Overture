"""Read agent session logs into a small SQLite index.

Agent files are only ever opened for reading. Each file is read from where the
last scan stopped, so repeat scans are quick. Indexed rows stay after an agent
deletes its old logs.
"""

import glob
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

PROMPT_LIMIT = 240

SCHEMA = """
CREATE TABLE IF NOT EXISTS files(
  path TEXT PRIMARY KEY, offset INTEGER NOT NULL, mtime REAL NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(
  id TEXT PRIMARY KEY, agent TEXT NOT NULL, session TEXT, ts REAL NOT NULL, cwd TEXT,
  branch TEXT, model TEXT, kind TEXT NOT NULL, text TEXT,
  tokens_in INTEGER NOT NULL DEFAULT 0, tokens_cached INTEGER NOT NULL DEFAULT 0,
  tokens_out INTEGER NOT NULL DEFAULT 0, file TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS events_session ON events(session);
CREATE INDEX IF NOT EXISTS events_file ON events(file);
"""

UPSERT = """
INSERT INTO events(id, agent, session, ts, cwd, branch, model, kind, text,
                   tokens_in, tokens_cached, tokens_out, file)
VALUES(:id, :agent, :session, :ts, :cwd, :branch, :model, :kind, :text,
       :tokens_in, :tokens_cached, :tokens_out, :file)
ON CONFLICT(id) DO UPDATE SET
  tokens_in = max(tokens_in, excluded.tokens_in),
  tokens_cached = max(tokens_cached, excluded.tokens_cached),
  tokens_out = max(tokens_out, excluded.tokens_out)
"""


def parse_time(value):
    """ISO 8601 text or epoch milliseconds to epoch seconds."""
    if isinstance(value, (int, float)):
        return value / 1000.0
    text = value.rstrip("Z").split("+")[0]
    if "." in text:
        head, fraction = text.split(".")
        text = head + "." + fraction[:6].ljust(6, "0")
        pattern = "%Y-%m-%dT%H:%M:%S.%f"
    else:
        pattern = "%Y-%m-%dT%H:%M:%S"
    return datetime.strptime(text, pattern).replace(tzinfo=timezone.utc).timestamp()


def clean_prompt(content):
    """First line or two of what the user typed; None for tool output and injected text."""
    if isinstance(content, list):
        parts = [p.get("text", "") for p in content
                 if isinstance(p, dict) and p.get("type") in ("text", "input_text")]
        parts = [p for p in parts if p and not p.lstrip().startswith("<")]
        content = " ".join(parts)
    if not isinstance(content, str):
        return None
    text = " ".join(content.split())
    if not text or text.startswith(("<", "Caveat:", "# AGENTS.md", "[Request interrupted",
                                    "Base directory for this skill:", "This session is being continued")):
        return None
    return text if len(text) <= PROMPT_LIMIT else text[:PROMPT_LIMIT - 1].rstrip() + "…"


def event(agent, key, ts, kind, **extra):
    row = dict(id=agent + ":" + key, agent=agent, ts=ts, kind=kind, session=None, cwd=None,
               branch=None, model=None, text=None, tokens_in=0, tokens_cached=0, tokens_out=0)
    row.update(extra)
    return row


def parse_claude(line, where, state):
    if b'"usage"' not in line and b'"user"' not in line:
        return None
    data = json.loads(line)
    message = data.get("message")
    if not isinstance(message, dict) or not data.get("timestamp"):
        return None
    common = dict(session=data.get("sessionId"), cwd=data.get("cwd"), branch=data.get("gitBranch"))
    ts = parse_time(data["timestamp"])
    if data.get("type") == "assistant":
        usage = message.get("usage") or {}
        return event("claude", message.get("id") or data.get("uuid") or where, ts, "reply",
                     model=message.get("model"),
                     tokens_in=(usage.get("input_tokens") or 0) + (usage.get("cache_creation_input_tokens") or 0),
                     tokens_cached=usage.get("cache_read_input_tokens") or 0,
                     tokens_out=usage.get("output_tokens") or 0, **common)
    if data.get("type") == "user" and not data.get("isMeta") and not data.get("isSidechain"):
        text = clean_prompt(message.get("content"))
        if text:
            return event("claude", data.get("uuid") or where, ts, "prompt", text=text, **common)
    return None


def parse_codex(line, where, state):
    """Codex states the folder and model once, so they are carried along in `state`."""
    if not any(k in line for k in (b'"session_meta"', b'"turn_context"', b'"token_count"', b'"message"')):
        return None
    data = json.loads(line)
    payload = data.get("payload") or {}
    kind = data.get("type")
    if kind == "session_meta":
        state.update(session=payload.get("id"), cwd=payload.get("cwd"),
                     branch=(payload.get("git") or {}).get("branch"))
        return None
    if kind == "turn_context":
        state.update(cwd=payload.get("cwd") or state.get("cwd"), model=payload.get("model"))
        return None
    common = {k: state.get(k) for k in ("session", "cwd", "branch", "model")}
    if kind == "event_msg" and payload.get("type") == "token_count":
        total = (payload.get("info") or {}).get("total_token_usage")
        if not total:
            return None
        # Totals run for the whole session and can repeat, so store the increase.
        before = state.get("total", [0, 0, 0])
        now = [total.get("input_tokens", 0), total.get("cached_input_tokens", 0), total.get("output_tokens", 0)]
        state["total"] = now
        used, cached, out = [max(0, a - b) for a, b in zip(now, before)]
        if not (used or out):
            return None
        return event("codex", where, parse_time(data["timestamp"]), "reply",
                     tokens_in=max(0, used - cached), tokens_cached=cached, tokens_out=out, **common)
    if kind == "response_item" and payload.get("type") == "message" and payload.get("role") == "user":
        text = clean_prompt(payload.get("content"))
        if text:
            return event("codex", where, parse_time(data["timestamp"]), "prompt", text=text, **common)
    return None


def parse_agy_history(line, where, state):
    data = json.loads(line)
    text = clean_prompt(data.get("display"))
    if not text or not data.get("workspace") or not data.get("timestamp"):
        return None
    return event("agy", where, parse_time(data["timestamp"]), "prompt", text=text,
                 session=data.get("conversationId") or "folder:" + data["workspace"], cwd=data["workspace"])


def parse_agy_transcript(line, where, state):
    data = json.loads(line)
    if data.get("source") != "MODEL" or not data.get("created_at"):
        return None
    # The folder is filled in afterwards from the prompt history.
    return event("agy", where, parse_time(data["created_at"]), "reply", session=where.split("/brain/")[1].split("/")[0])


SOURCES = {
    "claude": [("projects/**/*.jsonl", parse_claude)],
    "codex": [("sessions/**/*.jsonl", parse_codex), ("archived_sessions/**/*.jsonl", parse_codex)],
    "agy": [("history.jsonl", parse_agy_history),
            ("brain/*/.system_generated/logs/transcript.jsonl", parse_agy_transcript)],
}


class Index:
    def __init__(self, path):
        if str(path) != ":memory:":
            Path(str(path)).parent.mkdir(parents=True, exist_ok=True)
            os.close(os.open(str(path), os.O_CREAT | os.O_RDWR, 0o600))
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def scan(self, agents):
        """Read everything new. Returns warnings for files that could not be read."""
        warnings = []
        for agent, roots in agents.items():
            for root in roots:
                for pattern, parser in SOURCES[agent]:
                    for path in glob.glob(os.path.join(glob.escape(root), pattern), recursive=True):
                        try:
                            self._read(path, parser)
                        except (OSError, sqlite3.Error) as error:
                            warnings.append("Could not read %s: %s" % (path, error))
        self.db.execute(
            "UPDATE events SET cwd = (SELECT e.cwd FROM events e WHERE e.session = events.session "
            "AND e.cwd IS NOT NULL LIMIT 1) WHERE agent = 'agy' AND cwd IS NULL")
        self.db.commit()
        return warnings

    def _read(self, path, parser):
        info = os.stat(path)
        known = self.db.execute("SELECT * FROM files WHERE path = ?", (path,)).fetchone()
        offset, state = 0, {}
        if known:
            if known["offset"] == info.st_size and known["mtime"] == info.st_mtime:
                return
            if known["offset"] <= info.st_size:
                offset, state = known["offset"], json.loads(known["state"])
            else:
                self.db.execute("DELETE FROM events WHERE file = ?", (path,))
        with open(path, "rb") as handle:
            handle.seek(offset)
            for line in handle:
                if not line.endswith(b"\n"):
                    break  # still being written; picked up next time
                try:
                    row = parser(line, "%s@%d" % (path, offset), state)
                except (ValueError, KeyError, TypeError, AttributeError, IndexError):
                    row = None  # one odd line should not hide the rest of the session
                if row:
                    row["file"] = path
                    self.db.execute(UPSERT, row)
                offset += len(line)
        self.db.execute("REPLACE INTO files VALUES(?, ?, ?, ?)", (path, offset, info.st_mtime, json.dumps(state)))
        self.db.commit()

    def events_since(self, ts):
        return self.db.execute(
            "SELECT * FROM events WHERE ts >= ? AND cwd IS NOT NULL ORDER BY ts", (ts,)).fetchall()

    def last_seen(self):
        return self.db.execute(
            "SELECT cwd, agent, max(ts) AS ts FROM events WHERE cwd IS NOT NULL GROUP BY cwd, agent").fetchall()
