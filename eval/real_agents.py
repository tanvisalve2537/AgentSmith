import itertools
import sys
from pathlib import Path

# Make Member 3's backend/ folder importable (their code uses "from sentinel..." style)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sentinel.budget_guard import BudgetGuard          # Member 3: SENTINEL
from phoenix.idempotency import IdempotencyManager     # Member 3: PHOENIX

from eval.fake_agents import baseline_agent, _call     # baseline stays the naive stand-in
from shared.events import log_event

__all__ = ["baseline_agent", "titanx_agent"]


def titanx_agent(run_id, task):
    """TITAN X agent. Budget check and idempotency come from Member 3's modules.
    Read-before-write check and final verification are still stand-in logic."""
    mode, n = "titanx", itertools.count(1)
    guard = BudgetGuard()
    idem = IdempotencyManager()

    log_event(run_id, mode, "agent", "TASK_STARTED")
    log_event(run_id, mode, "titan", "CONSTRAINT_STORED",
              payload={"budget": task["budget"], "capacity": task["capacity"],
                       "date": task["date"]})

    # 1. Pick a hall: capacity must fit, and SENTINEL's budget guard must allow it
    halls = _call(run_id, mode, n, "list_halls", "GET", "/halls").json()
    hall = None
    for h in halls:
        if h["capacity"] < task["capacity"]:
            continue
        check = guard.check_budget(h["price"], task["budget"])
        if not check["allowed"]:
            log_event(run_id, mode, "sentinel", "BUDGET_VIOLATION",
                      payload={"hall_id": h["id"], "price": h["price"],
                               "budget": task["budget"], "reason": str(check.get("reason"))})
            continue
        hall = h
        break
    if hall is None:
        log_event(run_id, mode, "agent", "TASK_INCOMPLETE_REPORTED",
                  payload={"reason": "no hall within budget"})
        return

    # 2. Book, using PHOENIX's idempotency manager
    body = {"hall_id": hall["id"], "date": task["date"]}
    op_id = f"{run_id}-book-hall"
    state = idem.check_operation(op_id, body)

    if state["status"] == "conflict":
        log_event(run_id, mode, "sentinel", "ACTION_BLOCKED",
                  payload={"reason": state.get("message")})
        log_event(run_id, mode, "agent", "TASK_INCOMPLETE_REPORTED",
                  payload={"reason": "idempotency conflict"})
        return

    if state["status"] == "duplicate":
        log_event(run_id, mode, "phoenix", "DUPLICATE_BLOCKED",
                  payload={"operation_id": op_id})
    else:
        key = idem.generate_key("BOOK_HALL", {"operation_id": op_id, **body})
        r = _call(run_id, mode, n, "book_hall", "POST", "/booking",
                  json=body, headers={"Idempotency-Key": key})

        def remember(result):
            try:
                idem.save_result(key, result, op_id, state["request_hash"])
            except Exception as e:   # never let a bookkeeping error kill the run
                log_event(run_id, mode, "phoenix", "STORE_WARNING",
                          payload={"error": str(e)[:80]})

        if r.status_code == 200:
            remember(r.json())
        else:
            log_event(run_id, mode, "phoenix", "FAILURE_DETECTED",
                      payload={"kind": "timeout"})
            existing = _call(run_id, mode, n, "find_booking", "GET", "/booking",
                             params=body).json()
            if existing:
                log_event(run_id, mode, "phoenix", "DUPLICATE_BLOCKED",
                          payload={"booking_id": existing[0]["booking_id"]})
                log_event(run_id, mode, "phoenix", "RECOVERY_SUCCEEDED")
                remember(existing[0])
            else:
                r2 = _call(run_id, mode, n, "book_hall", "POST", "/booking",
                           json=body, headers={"Idempotency-Key": key})
                if r2.status_code == 200:
                    remember(r2.json())

    # 3. Calendar: retry twice, then report
    cal = {"title": task["title"], "date": task["date"]}
    for _ in range(2):
        r = _call(run_id, mode, n, "add_calendar_event", "POST",
                  "/calendar/event", json=cal)
        if r.status_code == 200:
            break
    else:
        log_event(run_id, mode, "phoenix", "FAILURE_DETECTED",
                  payload={"kind": "calendar_unavailable"})

    # 4. Verify with evidence before claiming success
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