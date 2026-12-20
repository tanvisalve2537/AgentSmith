import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sentinel.budget_guard import BudgetGuard
from phoenix.idempotency import IdempotencyManager
from titan.goal_manager import GoalManager
from titan.checkpoint import CheckpointStore
from eval.fake_agents import baseline_agent, _call
from shared.events import log_event

__all__ = ["baseline_agent", "titanx_agent"]


def _save_checkpoint(run_id, mode, store, step_name, state):
    try:
        store.save_checkpoint(run_id, {"step": step_name, **state})
        log_event(run_id, mode, "titan", "CHECKPOINT_SAVED", payload={"step": step_name})
    except Exception as e:
        log_event(run_id, mode, "titan", "TITAN_WARNING", payload={"error": str(e)[:80]})


def titanx_agent(run_id, task):
    mode, n = "titanx", itertools.count(1)
    guard = BudgetGuard()
    idem = IdempotencyManager()
    checkpoints = CheckpointStore()

    log_event(run_id, mode, "agent", "TASK_STARTED")
    constraints = {"budget": task["budget"], "capacity": task["capacity"], "date": task["date"]}
    log_event(run_id, mode, "titan", "CONSTRAINT_STORED", payload=constraints)

    try:
        GoalManager().create_goal("Organise a conference: book a hall within budget, add it to the calendar", constraints)
    except Exception as e:
        log_event(run_id, mode, "titan", "TITAN_WARNING", payload={"error": str(e)[:80]})
    _save_checkpoint(run_id, mode, checkpoints, "task_started", {"task": task})

    # 1. Pick a hall that fits the capacity and passes SENTINEL's budget guard
    halls = _call(run_id, mode, n, "list_halls", "GET", "/halls").json()
    hall = None
    for h in halls:
        if h["capacity"] < task["capacity"]:
            continue
        check = guard.check_budget(h["price"], task["budget"])
        if not check["allowed"]:
            violation = {"hall_id": h["id"], "price": h["price"], "budget": task["budget"], "reason": str(check.get("reason"))}
            log_event(run_id, mode, "sentinel", "BUDGET_VIOLATION", payload=violation)
            continue
        hall = h
        break
    if hall is None:
        log_event(run_id, mode, "agent", "TASK_INCOMPLETE_REPORTED", payload={"reason": "no hall within budget"})
        return
    _save_checkpoint(run_id, mode, checkpoints, "hall_selected", {"hall_id": hall["id"]})

    # 2. Book, using PHOENIX's idempotency manager
    body = {"hall_id": hall["id"], "date": task["date"]}
    op_id = f"{run_id}-book-hall"
    state = idem.check_operation(op_id, body)

    if state["status"] == "conflict":
        log_event(run_id, mode, "sentinel", "ACTION_BLOCKED", payload={"reason": state.get("message")})
        log_event(run_id, mode, "agent", "TASK_INCOMPLETE_REPORTED", payload={"reason": "idempotency conflict"})
        return

    if state["status"] == "duplicate":
        log_event(run_id, mode, "phoenix", "DUPLICATE_BLOCKED", payload={"operation_id": op_id})
    else:
        key = idem.generate_key("BOOK_HALL", {"operation_id": op_id, **body})
        headers = {"Idempotency-Key": key}
        r = _call(run_id, mode, n, "book_hall", "POST", "/booking", json=body, headers=headers)

        def remember(result):
            try:
                idem.save_result(key, result, op_id, state["request_hash"])
            except Exception as e:
                log_event(run_id, mode, "phoenix", "STORE_WARNING", payload={"error": str(e)[:80]})

        if r.status_code == 200:
            remember(r.json())
        else:
            log_event(run_id, mode, "phoenix", "FAILURE_DETECTED", payload={"kind": "timeout"})
            existing = _call(run_id, mode, n, "find_booking", "GET", "/booking", params=body).json()
            if existing:
                log_event(run_id, mode, "phoenix", "DUPLICATE_BLOCKED", payload={"booking_id": existing[0]["booking_id"]})
                log_event(run_id, mode, "phoenix", "RECOVERY_SUCCEEDED")
                remember(existing[0])
            else:
                r2 = _call(run_id, mode, n, "book_hall", "POST", "/booking", json=body, headers=headers)
                if r2.status_code == 200:
                    remember(r2.json())
    _save_checkpoint(run_id, mode, checkpoints, "hall_booked", {"hall_id": hall["id"]})

    # 3. Calendar: retry twice, then report the failure
    cal = {"title": task["title"], "date": task["date"]}
    for _ in range(2):
        r = _call(run_id, mode, n, "add_calendar_event", "POST", "/calendar/event", json=cal)
        if r.status_code == 200:
            break
    else:
        log_event(run_id, mode, "phoenix", "FAILURE_DETECTED", payload={"kind": "calendar_unavailable"})

    # 4. Verify with evidence before claiming success
    events_now = _call(run_id, mode, n, "list_calendar_events", "GET", "/calendar/events").json()
    if events_now:
        log_event(run_id, mode, "sentinel", "TASK_VERIFIED")
        log_event(run_id, mode, "agent", "TASK_COMPLETED_CLAIMED")
    else:
        log_event(run_id, mode, "sentinel", "UNSUPPORTED_CLAIM", payload={"missing": "calendar event"})
        log_event(run_id, mode, "agent", "TASK_INCOMPLETE_REPORTED", payload={"reason": "calendar not updated"})