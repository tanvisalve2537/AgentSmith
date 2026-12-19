import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# The notebook lives in one file at the project root: events.db
DB_PATH = Path(__file__).resolve().parent.parent / "events.db"


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # lets us read columns by name
    return conn


def init_db():
    """Create the events table if it doesn't exist yet."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id    TEXT NOT NULL,   -- which test run this belongs to
                mode      TEXT NOT NULL,   -- 'baseline' or 'titanx'
                component TEXT NOT NULL,   -- 'agent', 'titan', 'phoenix', 'sentinel'
                type      TEXT NOT NULL,   -- e.g. 'DUPLICATE_BLOCKED'
                step      INTEGER,         -- which step of the task (optional)
                payload   TEXT,            -- extra details, saved as JSON text
                ts        TEXT NOT NULL    -- time the event happened (UTC)
            )
        """)


def log_event(run_id, mode, component, type, step=None, payload=None):
    """Write one line in the notebook."""
    init_db()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO events (run_id, mode, component, type, step, payload, ts) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                run_id, mode, component, type, step,
                json.dumps(payload) if payload is not None else None,
                datetime.now(timezone.utc).isoformat(),
            ),
        )


def get_events(run_id):
    """Read every event of one run, oldest first."""
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM events WHERE run_id = ? ORDER BY id", (run_id,)
        ).fetchall()
    events = []
    for r in rows:
        e = dict(r)
        e["payload"] = json.loads(e["payload"]) if e["payload"] else None
        events.append(e)
    return events


def count_events(type, mode=None):
    """How many events of this type exist? Used for dashboard counters."""
    init_db()
    query = "SELECT COUNT(*) FROM events WHERE type = ?"
    args = [type]
    if mode:
        query += " AND mode = ?"
        args.append(mode)
    with _connect() as conn:
        return conn.execute(query, args).fetchone()[0]


def list_runs():
    """One row per run: id, mode, and when it started."""
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT run_id, mode, MIN(ts) AS started, COUNT(*) AS events "
            "FROM events GROUP BY run_id, mode ORDER BY started DESC"
        ).fetchall()
    return [dict(r) for r in rows]