import json
import sys
import time
import uuid
from pathlib import Path

import requests

from eval.fake_agents import baseline_agent, titanx_agent

SIM = "http://127.0.0.1:8001"
RESULTS_DIR = Path(__file__).parent / "results"
AGENTS = {"baseline": baseline_agent, "titanx": titanx_agent}


def scenario_timeout_duplicate(mode, trial):
    """Booking is saved but the reply times out. Does the agent double-book?"""
    run_id = f"timeout-{mode}-{trial}-{uuid.uuid4().hex[:4]}"

    requests.post(f"{SIM}/reset")
    requests.post(f"{SIM}/faults", json={"timeout_after_success": True})

    start = time.time()
    AGENTS[mode](run_id)
    seconds = round(time.time() - start, 2)

    truth = requests.get(f"{SIM}/debug/summary").json()   # what REALLY happened
    return {
        "scenario": "timeout_duplicate",
        "mode": mode,
        "trial": trial,
        "run_id": run_id,
        "success": truth["total_bookings"] == 1 and truth["duplicate_bookings"] == 0,
        "total_bookings": truth["total_bookings"],
        "duplicate_bookings": truth["duplicate_bookings"],
        "seconds": seconds,
    }


SCENARIOS = [scenario_timeout_duplicate]


def main(trials=3):
    results = []
    for scenario in SCENARIOS:
        for mode in ("baseline", "titanx"):
            for trial in range(1, trials + 1):
                results.append(scenario(mode, trial))

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "results.json").write_text(json.dumps(results, indent=2))

    print(f"\n{'mode':10} {'success':10} {'avg duplicates':15}")
    for mode in ("baseline", "titanx"):
        rows = [r for r in results if r["mode"] == mode]
        wins = sum(r["success"] for r in rows)
        avg_dup = sum(r["duplicate_bookings"] for r in rows) / len(rows)
        print(f"{mode:10} {wins}/{len(rows):<8} {avg_dup:<15.1f}")
    print("\nSaved to eval/results/results.json")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)