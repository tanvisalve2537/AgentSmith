"""CLI:  python -m agent --mode baseline --fail timeout_after_success"""
from __future__ import annotations

import argparse
import json

from .local_sim import FailureConfig
from .prompts import DEFAULT_TASK


def _parse_failures(items: list[str]) -> FailureConfig:
    fc = FailureConfig()
    for item in items:
        key, _, val = item.partition("=")
        if key == "crash_at_call":
            fc.crash_at_call = int(val)
        elif key == "failure_rate":
            fc.failure_rate = float(val)
        elif hasattr(fc, key):
            setattr(fc, key, True)
        else:
            raise SystemExit(f"unknown failure '{key}'")
    return fc


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m agent")
    p.add_argument("--mode", choices=["baseline", "titanx"], default="baseline")
    p.add_argument("--task", default=DEFAULT_TASK)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--fail", action="append", default=[],
                   help="timeout_after_success | timeout_before_write | invalid_booking_response | "
                        "calendar_fail | crash_at_call=N | failure_rate=0.1 (repeatable)")
    p.add_argument("--ping", action="store_true", help="send one tiny message to the model and time it")
    p.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = p.parse_args()

    if a.ping:
        import time

        from .config import get_settings
        from .runner import build_llm
        from .timeout import call_with_timeout

        st = get_settings()
        print(f"provider={st.llm_provider} model={st.openai_model} timeout={st.llm_timeout:g}s")
        t0 = time.time()
        reply = call_with_timeout(lambda: build_llm(st).invoke("Reply with the single word: pong"), 60)
        from .textutil import message_text

        print(f"OK in {time.time() - t0:.1f}s -> {message_text(reply)!r}")
        return

    from .runner import run_task

    res = run_task(task=a.task, mode=a.mode, seed=a.seed, failures=_parse_failures(a.fail))
    if a.json:
        print(json.dumps(res, indent=2, default=str))
        return
    print(f"\nrun_id   : {res['run_id']}")
    print(f"status   : {res['status']}   steps={res['steps']}  tool_calls={res['tool_calls']}  "
          f"tokens={res['tokens']}  time={res['duration_s']}s")
    print(f"answer   : {res['final_answer']}")
    print(f"truth    : {json.dumps(res['ground_truth'])}")
    if res["error"]:
        print(f"error    : {res['error']}")


if __name__ == "__main__":
    main()
