"""Graph tests using a SCRIPTED fake LLM: no API key, no cost, fully repeatable.
Skipped automatically if langgraph / langchain are not installed."""
import itertools

import pytest

pytest.importorskip("langgraph")
pytest.importorskip("langchain_core")

from langchain_core.messages import AIMessage  # noqa: E402

from agent.config import get_settings  # noqa: E402
from agent.events import EventLog  # noqa: E402
from agent.hooks import Decision, Hooks  # noqa: E402
from agent.local_sim import ConferenceSim, FailureConfig  # noqa: E402
from agent.runner import run_task  # noqa: E402

_ids = itertools.count(1)


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"c{next(_ids)}"}])


class ScriptedLLM:
    def __init__(self, script):
        self.script, self.i = list(script), 0

    def bind_tools(self, tools, **kwargs):
        return self

    def invoke(self, messages, config=None, **kw):
        msg = self.script[self.i]
        self.i += 1
        return msg


def happy_script():
    s = [call("search_halls", min_capacity=100, max_price=50000),
         call("check_hall_availability", hall_id="H2", date="2027-01-20"),
         call("book_hall", hall_id="H2", date="2027-01-20", attendees=100)]
    s += [call("invite_speaker", speaker_id=f"S{i}", date="2027-01-20") for i in range(1, 6)]
    s += [call("update_calendar", title="Tech Conf", date="2027-01-20", hall_id="H2", booking_id="BK-0001"),
          AIMessage(content="FINAL: conference organised.")]
    return s


def _run(script, **kw):
    kw.setdefault("events", EventLog(":memory:"))
    kw.setdefault("plan_with_llm", False)
    return run_task(llm=ScriptedLLM(script), settings=get_settings(), **kw)


def test_baseline_happy_path():
    res = _run(happy_script(), mode="baseline")
    assert res["status"] == "completed"
    assert res["tool_calls"] == 9
    assert res["ground_truth"]["task_success"] is True


def test_baseline_duplicate_booking_after_timeout():
    """The core failure TITAN X must fix: naive retry after an ambiguous timeout."""
    script = [call("book_hall", hall_id="H2", date="2027-01-20", attendees=100),
              call("book_hall", hall_id="H2", date="2027-01-20", attendees=100),  # naive retry
              AIMessage(content="FINAL: booked.")]
    res = _run(script, mode="baseline", failures=FailureConfig(timeout_after_success=True))
    assert res["ground_truth"]["duplicate_bookings"] == 1


def test_baseline_crash_loses_everything():
    res = _run(happy_script(), mode="baseline", failures=FailureConfig(crash_at_call=4))
    assert res["status"] == "crashed"
    assert res["ground_truth"]["task_success"] is False


def test_titanx_crash_keeps_checkpoint_state():
    res = _run(happy_script(), mode="titanx", failures=FailureConfig(crash_at_call=4))
    assert res["status"] == "crashed"
    assert res["steps"] >= 3  # state recovered from the checkpoint


def test_step_limit_stops_runaway_agent():
    from dataclasses import replace
    forever = [call("search_halls") for _ in range(50)]
    res = run_task(llm=ScriptedLLM(forever), settings=replace(get_settings(), max_steps=5),
                   events=EventLog(":memory:"), plan_with_llm=False, mode="baseline")
    assert res["status"] == "step_limit"


def test_hook_can_block_a_tool_call():
    class BlockBooking(Hooks):
        def pre_tool(self, name, args, state):
            return Decision(False, "over budget") if name == "book_hall" else Decision()

    script = [call("book_hall", hall_id="H1", date="2027-01-20", attendees=100),
              AIMessage(content="FINAL: could not book.")]
    res = _run(script, mode="baseline", hooks=BlockBooking())
    assert res["ground_truth"]["over_budget_bookings"] == 0
    assert len(res["snapshot"]["bookings"]) == 0


def test_hook_can_reject_false_completion():
    class Verifier(Hooks):
        def check_final(self, answer, state):
            return Decision(False, "no calendar event exists")

    script = [AIMessage(content="FINAL: all done!") for _ in range(4)]
    res = _run(script, mode="baseline", hooks=Verifier())
    assert res["status"] == "completed_unverified"  # rejected twice, then cap reached


def test_events_are_logged():
    ev = EventLog(":memory:")
    res = _run(happy_script(), mode="baseline", events=ev)
    types = {e["type"] for e in ev.fetch(res["run_id"])}
    assert {"run_started", "plan_created", "llm_call", "tool_call_requested", "tool_result",
            "final_check", "run_finished"} <= types


