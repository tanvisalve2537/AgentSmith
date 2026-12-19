import sys
from shared import events


def print_table(rows, columns):
    """Print a list of dictionaries as a neat table."""
    if not rows:
        print("(nothing here yet)")
        return
    widths = {c: max(len(c), max(len(str(r.get(c, ""))) for r in rows)) for c in columns}
    header = "  ".join(c.ljust(widths[c]) for c in columns)
    print(header)
    print("-" * len(header))
    for r in rows:
        print("  ".join(str(r.get(c, "")).ljust(widths[c]) for c in columns))


def show_runs():
    runs = events.list_runs()
    print_table(runs, ["run_id", "mode", "events", "started"])
    print("\nTo see one run:  python -m shared.peek RUN_ID")


def show_run(run_id):
    rows = events.get_events(run_id)
    for r in rows:
        r["time"] = r["ts"][11:19]                     # just HH:MM:SS
        text = str(r["payload"]) if r["payload"] else ""
        r["payload"] = text[:50]                        # keep lines short
    print_table(rows, ["time", "mode", "component", "type", "step", "payload"])


def add_demo():
    """Add two sample runs so you can see what the table looks like."""
    b, t = "demo-baseline", "demo-titanx"
    events.log_event(b, "baseline", "agent", "TOOL_CALL", 1, {"tool": "book_hall"})
    events.log_event(b, "baseline", "agent", "TOOL_RESULT", 1, {"status": 504})
    events.log_event(b, "baseline", "agent", "TOOL_CALL", 2, {"tool": "book_hall (retry)"})
    events.log_event(t, "titanx", "agent", "TOOL_CALL", 1, {"tool": "book_hall"})
    events.log_event(t, "titanx", "phoenix", "FAILURE_DETECTED", 1, {"kind": "timeout"})
    events.log_event(t, "titanx", "phoenix", "DUPLICATE_BLOCKED", 2, {"key": "conf-hall-001"})
    events.log_event(t, "titanx", "sentinel", "TASK_VERIFIED", 3, {"booking_id": "BK-1A2B3C"})
    print("Added 2 demo runs.")


def clear_all():
    events.init_db()
    with events._connect() as conn:
        conn.execute("DELETE FROM events")
    print("All events deleted.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        show_runs()
    elif args[0] == "--demo":
        add_demo()
    elif args[0] == "--clear":
        clear_all()
    else:
        show_run(args[0])