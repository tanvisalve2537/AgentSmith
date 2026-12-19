"""Planner: turns the user's task into constraints + subtasks.

Two layers:
  1. regex extraction (deterministic, free) - always runs
  2. optional LLM extraction - richer subtasks; regex fills any constraint the LLM missed
If the LLM output is bad, the regex plan is used. The planner never crashes the run.
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from .prompts import PLANNER_PROMPT
from .schemas import Constraints, Plan, Subtask
from .textutil import message_text

DEFAULT_YEAR = 2027
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
          "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def _iso(day: int, mon: str, year: Optional[str]) -> str:
    return f"{int(year) if year else DEFAULT_YEAR:04d}-{_MONTHS[mon[:3].lower()]:02d}-{day:02d}"


def parse_constraints(task: str) -> Constraints:
    c = Constraints()
    m = re.search(r"(?<![a-z])(?:\u20b9|rs\.?|inr)\s*([\d,]+)\s*(k)?", task, re.I)
    if m:
        val = int(m.group(1).replace(",", "") or 0)
        c.budget_inr = val * 1000 if m.group(2) else val
    m = re.search(r"(\d[\d,]*)\s*(?:people|persons|attendees|guests|participants|delegates)", task, re.I)
    if m:
        c.capacity = int(m.group(1).replace(",", ""))
    m = re.search(r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+speakers", task, re.I)
    if m:
        v = m.group(1).lower()
        c.speakers_count = int(v) if v.isdigit() else _WORDS[v]
    months = "|".join(_MONTHS)
    m = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({months})[a-z]*\.?(?:,?\s+(\d{{4}}))?", task, re.I)
    if m:
        c.date = _iso(int(m.group(1)), m.group(2), m.group(3))
    else:
        m = re.search(rf"\b({months})[a-z]*\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?", task, re.I)
        if m:
            c.date = _iso(int(m.group(2)), m.group(1), m.group(3))
    return c


def default_plan(task: str, c: Constraints) -> Plan:
    subtasks = [
        Subtask(id="T01", description="Search halls that fit the capacity and budget"),
        Subtask(id="T02", description="Check hall availability on the event date", depends_on=["T01"]),
        Subtask(id="T03", description="Book the chosen hall (price must be within budget)", depends_on=["T02"]),
        Subtask(id="T04", description="Verify the booking exists and record the booking_id", depends_on=["T03"]),
        Subtask(id="T05", description="Check speaker availability on the event date"),
        Subtask(id="T06", description="Invite the required number of available speakers", depends_on=["T05"]),
        Subtask(id="T07", description="Update the event calendar with the hall booking", depends_on=["T04"]),
    ]
    done = [
        "A confirmed booking exists for a hall within budget and capacity",
        f"{c.speakers_count or 'The required number of'} speakers are invited and available",
        "The calendar contains the event on the event date",
    ]
    return Plan(objective=task.strip(), constraints=c, subtasks=subtasks, completion_conditions=done)


def _extract_json(text: str) -> dict[str, Any]:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object in planner output")
    return json.loads(text[start:end + 1])


def make_plan(task: str, llm: Any = None) -> tuple[Plan, int]:
    """Return (plan, tokens_used). Pass llm=None for regex-only planning."""
    regex_c = parse_constraints(task)
    fallback = default_plan(task, regex_c)
    if llm is None:
        return fallback, 0
    tokens = 0
    try:
        resp = llm.invoke(PLANNER_PROMPT.format(task=task))
        tokens = int((getattr(resp, "usage_metadata", None) or {}).get("total_tokens", 0))
        plan = Plan.model_validate(_extract_json(message_text(resp)))
        for field in ("budget_inr", "capacity", "speakers_count", "date"):
            if getattr(plan.constraints, field) is None and getattr(regex_c, field) is not None:
                setattr(plan.constraints, field, getattr(regex_c, field))
        if not plan.subtasks:
            raise ValueError("planner returned no subtasks")
        return plan, tokens
    
    except Exception as exc:
        print(f"PLANNER ERROR: {type(exc).__name__}: {exc}")
        return fallback, tokens

