"""SQLite event log: the source of truth TITAN / PHOENIX / SENTINEL / dashboard read.

Every important thing the agent does is one row: run_id, mode, type, JSON payload.
Event types written by the agent: run_started, plan_created, llm_call,
tool_call_requested, tool_blocked, tool_result, tool_error, final_check,
run_finished, run_crashed.  The other members may add their own types.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from typing import Any, Optional

_SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ts      REAL NOT NULL,
    run_id  TEXT NOT NULL,
    mode    TEXT NOT NULL,
    type    TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_run ON events(run_id);
"""


class EventLog:
    def __init__(self, path: str = "data/titanx.db"):
        self.path = path
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def log(self, run_id: str, mode: str, type_: str, payload: Optional[dict[str, Any]] = None) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO events (ts, run_id, mode, type, payload) VALUES (?,?,?,?,?)",
                (time.time(), run_id, mode, type_, json.dumps(payload or {}, default=str)),
            )
            self._conn.commit()

    def fetch(self, run_id: str, type_: Optional[str] = None) -> list[dict]:
        q, args = "SELECT ts, run_id, mode, type, payload FROM events WHERE run_id=?", [run_id]
        if type_:
            q += " AND type=?"
            args.append(type_)
        with self._lock:
            rows = self._conn.execute(q + " ORDER BY id", args).fetchall()
        return [{"ts": r[0], "run_id": r[1], "mode": r[2], "type": r[3], "payload": json.loads(r[4])}
                for r in rows]
