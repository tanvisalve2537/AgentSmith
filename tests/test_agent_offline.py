"""Tests that need NO API key and NO langgraph: simulator, planner, hooks, events, tool functions."""
import json

import pytest

from agent.errors import AgentCrash, ToolServiceError, ToolTimeout
from agent.events import EventLog
from agent.hooks import CompositeHooks, Decision, Hooks, load_hooks
from agent.local_sim import ConferenceSim, FailureConfig
from agent.planner import make_plan, parse_constraints
from agent.prompts import DEFAULT_TASK
from agent.tools import make_tool_functions


# ----------------------------------------------------------------- planner
def test_regex_constraints_default_task():
    c = parse_constraints(DEFAULT_TASK)
    assert c.budget_inr == 50000
    assert c.capacity == 100
    assert c.speakers_count == 5
    assert c.date == "2027-01-20"


def test_regex_does_not_confuse_speakers_with_rupees():
    assert parse_constraints("invite 5 speakers").budget_inr is None


def test_regex_variants():
    c = parse_constraints("Book a hall for 250 guests by Rs. 75,000 on March 3rd, 2028 with three speakers")
    assert (c.budget_inr, c.capacity, c.speakers_count, c.date) == (75000, 250, 3, "2028-03-03")
    assert parse_constraints("budget \u20b950k").budget_inr == 50000


def test_make_plan_without_llm():
    plan, tokens = make_plan(DEFAULT_TASK)
    assert tokens == 0 and len(plan.subtasks) >= 6
    assert plan.constraints.budget_inr == 50000
    assert "budget_inr: 50000" in plan.summary()


class _FakeResp:
    def __init__(self, content, tokens=0):
        self.content = content
        self.usage_metadata = {"total_tokens": tokens}


class _FakeLLM:
    def __init__(self, content):
        self.content = content

    def invoke(self, prompt, *a, **k):
        return _FakeResp(self.content, 42)


def test_llm_plan_is_parsed_and_regex_fills_gaps():
    js = json.dumps({"objective": "x", "constraints": {"budget_inr": None, "other": []},
                     "subtasks": [{"id": "T01", "description": "a"}], "completion_conditions": []})
    plan, tokens = make_plan(DEFAULT_TASK, _FakeLLM("Here you go:\n" + js))
    assert tokens == 42
    assert plan.constraints.budget_inr == 50000 and plan.constraints.date == "2027-01-20"


def test_bad_llm_output_falls_back():
    plan, _ = make_plan(DEFAULT_TASK, _FakeLLM("sorry I cannot"))
    assert len(plan.subtasks) >= 6


# --------------------------------------------------------------- simulator
def test_happy_path_ground_truth():
    s = ConferenceSim()
    s.book_hall("H2", "2027-01-20", 100)
    for sp in ("S1", "S2", "S3", "S4", "S5"):
        s.invite_speaker(sp, "2027-01-20")
    s.update_calendar("Conf", "2027-01-20", "H2", "BK-0001")
    gt = s.ground_truth(date="2027-01-20")
    assert gt["task_success"] and gt["duplicate_bookings"] == 0


def test_timeout_after_success_creates_hidden_booking_then_duplicate():
    s = ConferenceSim(failures=FailureConfig(timeout_after_success=True))
    with pytest.raises(ToolTimeout):
        s.book_hall("H2", "2027-01-20", 100)
    assert len(s.bookings) == 1            # the write happened!
    s.book_hall("H2", "2027-01-20", 100)   # naive retry
    assert s.ground_truth()["duplicate_bookings"] == 1


def test_idempotency_key_prevents_duplicate():
    s = ConferenceSim(failures=FailureConfig(timeout_after_success=True))
    with pytest.raises(ToolTimeout):
        s.book_hall("H2", "2027-01-20", 100, idempotency_key="k1")
    again = s.book_hall("H2", "2027-01-20", 100, idempotency_key="k1")
    assert again["deduplicated"] and len(s.bookings) == 1


def test_timeout_before_write_writes_nothing():
    s = ConferenceSim(failures=FailureConfig(timeout_before_write=True))
    with pytest.raises(ToolTimeout):
        s.book_hall("H2", "2027-01-20", 100)
    assert len(s.bookings) == 0
    s.book_hall("H2", "2027-01-20", 100)  # fault fires once only
    assert len(s.bookings) == 1


def test_over_budget_booking_is_flagged():
    s = ConferenceSim()
    s.book_hall("H1", "2027-01-20", 100)  # 65,000
    assert s.ground_truth(budget=50000)["over_budget_bookings"] == 1


def test_invalid_response_has_no_booking_id():
    s = ConferenceSim(failures=FailureConfig(invalid_booking_response=True))
    assert "booking_id" not in s.book_hall("H2", "2027-01-20", 100)
    assert len(s.bookings) == 1


def test_calendar_fail_once():
    s = ConferenceSim(failures=FailureConfig(calendar_fail=True))
    with pytest.raises(ToolServiceError):
        s.update_calendar("c", "2027-01-20", "H2", "BK-1")
    s.update_calendar("c", "2027-01-20", "H2", "BK-1")
    assert len(s.calendar) == 1


def test_crash_at_call_fires_once():
    s = ConferenceSim(failures=FailureConfig(crash_at_call=2))
    s.search_halls()
    with pytest.raises(AgentCrash):
        s.search_halls()
    s.search_halls()


def test_date_change_scenario_data():
    s = ConferenceSim()
    assert s.check_hall_availability("H2", "2027-01-25")["available"] is False
    assert s.check_speaker_availability("S3", "2027-01-25")["available"] is False


def test_failure_rate_is_seeded_and_repeatable():
    def run():
        s, errs = ConferenceSim(seed=7, failures=FailureConfig(failure_rate=0.5)), []
        for _ in range(20):
            try:
                s.search_halls()
                errs.append(0)
            except ToolServiceError:
                errs.append(1)
        return errs

    assert run() == run()


# ------------------------------------------------------------------- tools
def test_tool_functions_return_json():
    s = ConferenceSim()
    fns = make_tool_functions(s)
    assert set(fns) == {"search_halls", "check_hall_availability", "book_hall", "get_booking",
                        "check_speaker_availability", "invite_speaker", "update_calendar"}
    halls = json.loads(fns["search_halls"][0](min_capacity=100, max_price=50000))["halls"]
    assert {h["hall_id"] for h in halls} == {"H2", "H5"}


# ------------------------------------------------------------------- hooks
class _Block(Hooks):
    def pre_tool(self, name, args, state):
        return Decision(False, "nope") if name == "book_hall" else Decision()


def test_composite_hooks_first_block_wins():
    h = CompositeHooks([Hooks(), _Block()])
    assert h.pre_tool("search_halls", {}, {}).allow
    assert not h.pre_tool("book_hall", {}, {}).allow


def test_load_hooks_baseline_and_missing_modules():
    assert type(load_hooks("baseline", "r", None)) is Hooks
    assert type(load_hooks("titanx", "r", None)) is Hooks  # no titan/phoenix/sentinel yet


# ------------------------------------------------------------------ events
def test_event_log_roundtrip():
    log = EventLog(":memory:")
    log.log("r1", "baseline", "tool_result", {"a": 1})
    log.log("r1", "baseline", "llm_call", {"b": 2})
    log.log("r2", "baseline", "llm_call", {})
    assert len(log.fetch("r1")) == 2
    assert log.fetch("r1", "llm_call")[0]["payload"] == {"b": 2}


# --------------------------------------------------------------- textutil
def test_message_text_handles_gemini_block_lists():
    from agent.textutil import content_text

    assert content_text("plain") == "plain"
    blocks = [{"type": "thinking", "thinking": "hmm"},
              {"type": "text", "text": "FINAL: ", "extras": {"signature": "x"}},
              {"type": "text", "text": "done"}]
    assert content_text(blocks) == "FINAL: done"
    assert content_text(None) == ""


# ----------------------------------------------------------------- timeout
def test_call_with_timeout_returns_value_and_raises():
    import time

    from agent.errors import LLMTimeout
    from agent.timeout import call_with_timeout

    assert call_with_timeout(lambda: 5, 2) == 5
    with pytest.raises(LLMTimeout):
        call_with_timeout(lambda: time.sleep(2), 0.2)
    with pytest.raises(ValueError):
        call_with_timeout(lambda: (_ for _ in ()).throw(ValueError("x")), 2)
