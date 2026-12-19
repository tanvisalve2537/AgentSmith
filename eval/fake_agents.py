import itertools

import requests

from shared.events import log_event

SIM = "http://127.0.0.1:8001"


def _call(run_id, mode, n, tool, method, path, **kwargs):
    """One tool call: logs the call and its result, returns the response."""
    step = next(n)
    log_event(run_id, mode, "agent", "TOOL_CALL", step, {"tool": tool})
    r = requests.request(method, f"{SIM}{path}", **kwargs)
    log_event(run_id, mode, "agent", "TOOL_RESULT", step,
              {"tool": tool, "status": r.status_code})
    return r


def baseline_agent(run_id, task):
    """Naive stand-in: takes the first hall that fits, retries blindly,
    ignores the budget, and always claims success."""
    mode, n = "baseline", itertools.count(1)
    log_event(run_id, mode, "agent", "TASK_STARTED")

    halls = _call(run_id, mode, n, "list_halls", "GET", "/halls").json()
    hall = next(h for h in halls if h["capacity"] >= task["capacity"])
    body = {"hall_id": hall["id"], "date": task["date"]}

    for _ in range(3):
        r = _call(run_id, mode, n, "book_hall", "POST", "/booking", json=body)
        if r.status_code == 200:
            break

    _call(run_id, mode, n, "add_calendar_event", "POST", "/calendar/event",
          json={"title": task["title"], "date": task["date"]})

    log_event(run_id, mode, "agent", "TASK_COMPLETED_CLAIMED")


def titanx_agent(run_id, task):
    """Careful stand-in: respects the budget, uses an idempotency key,
    checks before retrying, and verifies before claiming success."""
    mode, n = "titanx", itertools.count(1)
    log_event(run_id, mode, "agent", "TASK_STARTED")
    log_event(run_id, mode, "titan", "CONSTRAINT_STORED",
              payload={"budget": task["budget"], "capacity": task["capacity"],
                       "date": task["date"]})

    # Pick a hall that fits the capacity AND the budget
    halls = _call(run_id, mode, n, "list_halls", "GET", "/halls").json()
    hall = None
    for h in halls:
        if h["capacity"] < task["capacity"]:
            continue
        if h["price"] > task["budget"]:
            log_event(run_id, mode, "sentinel", "BUDGET_VIOLATION",
                      payload={"hall_id": h["id"], "price": h["price"],
                               "budget": task["budget"]})
            continue
        hall = h
        break
    if hall is None:
        log_event(run_id, mode, "agent", "TASK_INCOMPLETE_REPORTED",
                  payload={"reason": "no hall within budget"})
        return

    # Book with an idempotency key; after a failure, check before retrying
    body = {"hall_id": hall["id"], "date": task["date"]}
    key = f"{run_id}-book-hall"
    r = _call(run_id, mode, n, "book_hall", "POST", "/booking",
              json=body, headers={"Idempotency-Key": key})
    if r.status_code != 200:
        log_event(run_id, mode, "phoenix", "FAILURE_DETECTED",
                  payload={"kind": "timeout"})
        existing = _call(run_id, mode, n, "find_booking", "GET", "/booking",
                         params=body).json()
        if existing:
            log_event(run_id, mode, "phoenix", "DUPLICATE_BLOCKED",
                      payload={"booking_id": existing[0]["booking_id"]})
            log_event(run_id, mode, "phoenix", "RECOVERY_SUCCEEDED")
        else:
            _call(run_id, mode, n, "book_hall", "POST", "/booking",
                  json=body, headers={"Idempotency-Key": key})

    # Calendar: retry twice, then give up
    cal = {"title": task["title"], "date": task["date"]}
    for _ in range(2):
        r = _call(run_id, mode, n, "add_calendar_event", "POST",
                  "/calendar/event", json=cal)
        if r.status_code == 200:
            break
    else:
        log_event(run_id, mode, "phoenix", "FAILURE_DETECTED",
                  payload={"kind": "calendar_unavailable"})

    # Verify with evidence before claiming success
    events_now = _call(run_id, mode, n, "list_calendar_events", "GET",
                       "/calendar/events").json()
    if events_now:
        log_event(run_id, mode, "sentinel", "TASK_VERIFIED")
        log_event(run_id, mode, "agent", "TASK_COMPLETED_CLAIMED")
    else:
        log_event(run_id, mode, "sentinel", "UNSUPPORTED_CLAIM",
                  payload={"missing": "calendar event"})
        log_event(run_id, mode, "agent", "TASK_INCOMPLETE_REPORTED",
                  payload={"reason": "calendar not updated"})