import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from shared import events

app = FastAPI(title="TITAN X API")

# Lets the React dashboard (running on another port) call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

RESULTS_FILE = Path(__file__).resolve().parent.parent / "eval" / "results" / "results.json"


class Decision(BaseModel):
    decision: str  # "approve" or "reject"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/runs")
def get_runs():
    """All runs, newest first. Feeds the run list on the dashboard."""
    return events.list_runs()


@app.get("/runs/{run_id}/events")
def get_run_events(run_id: str):
    """Every event in one run, oldest first. Feeds the live execution page."""
    rows = events.get_events(run_id)
    if not rows:
        raise HTTPException(404, "run not found")
    return rows


@app.get("/metrics")
def get_metrics():
    """Event counts per mode. Feeds the dashboard counters and comparison charts."""
    events.init_db()
    with events._connect() as conn:
        rows = conn.execute(
            "SELECT mode, type, COUNT(*) AS n FROM events GROUP BY mode, type"
        ).fetchall()
    result = {"baseline": {}, "titanx": {}}
    for r in rows:
        result.setdefault(r["mode"], {})[r["type"]] = r["n"]
    return result


@app.get("/results")
def get_results():
    """Benchmark results written by the eval runner. Feeds the comparison charts."""
    if not RESULTS_FILE.exists():
        return []
    return json.loads(RESULTS_FILE.read_text())


@app.post("/runs/{run_id}/decision")
def post_decision(run_id: str, body: Decision):
    """A human answers PHOENIX's question, e.g. 'booking status unclear, wait?'"""
    if body.decision not in ("approve", "reject"):
        raise HTTPException(400, "decision must be 'approve' or 'reject'")
    rows = events.get_events(run_id)
    if not rows:
        raise HTTPException(404, "run not found")
    events.log_event(run_id, rows[0]["mode"], "human", "HUMAN_DECISION",
                     payload={"decision": body.decision})
    return {"run_id": run_id, "decision": body.decision}


@app.get("/runs/{run_id}/decision")
def get_decision(run_id: str):
    """PHOENIX calls this to check if the human has answered yet."""
    rows = [e for e in events.get_events(run_id) if e["type"] == "HUMAN_DECISION"]
    if not rows:
        return {"run_id": run_id, "decision": None}
    return {"run_id": run_id, "decision": rows[-1]["payload"]["decision"]}