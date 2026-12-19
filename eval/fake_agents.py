import requests
from shared.events import log_event

SIM = "http://127.0.0.1:8001"
BODY = {"hall_id": "H2", "date": "2027-01-20"}


def baseline_agent(run_id):
    """Naive agent: if a call fails, just try again. No idempotency key."""
    log_event(run_id, "baseline", "agent", "TASK_STARTED")
    for attempt in range(1, 4):
        log_event(run_id, "baseline", "agent", "TOOL_CALL", attempt, {"tool": "book_hall"})
        r = requests.post(f"{SIM}/booking", json=BODY)
        log_event(run_id, "baseline", "agent", "TOOL_RESULT", attempt, {"status": r.status_code})
        if r.status_code == 200:
            break
    log_event(run_id, "baseline", "agent", "TASK_COMPLETED_CLAIMED")


def titanx_agent(run_id):
    """Careful agent: idempotency key, and check before retrying."""
    log_event(run_id, "titanx", "agent", "TASK_STARTED")
    key = f"{run_id}-book-hall"

    log_event(run_id, "titanx", "agent", "TOOL_CALL", 1, {"tool": "book_hall"})
    r = requests.post(f"{SIM}/booking", json=BODY, headers={"Idempotency-Key": key})
    log_event(run_id, "titanx", "agent", "TOOL_RESULT", 1, {"status": r.status_code})

    if r.status_code != 200:
        log_event(run_id, "titanx", "phoenix", "FAILURE_DETECTED", 1, {"kind": "timeout"})
        existing = requests.get(f"{SIM}/booking", params=BODY).json()
        if existing:
            log_event(run_id, "titanx", "phoenix", "DUPLICATE_BLOCKED", 2,
                      {"booking_id": existing[0]["booking_id"]})
            log_event(run_id, "titanx", "phoenix", "RECOVERY_SUCCEEDED", 2)
        else:
            requests.post(f"{SIM}/booking", json=BODY, headers={"Idempotency-Key": key})

    log_event(run_id, "titanx", "agent", "TASK_COMPLETED_CLAIMED")