"""Minimal in-process conference simulator so Member 1 can work alone.

Member 4 will build the full simulator (shared across all members). Anything with
the same method names can be passed to run_task(backend=...) instead of this class.

Faults fire ONCE per run, so a retry can succeed and recovery is testable:
  timeout_before_write     book_hall raises ToolTimeout, NOTHING was written
  timeout_after_success    book_hall WRITES the booking, then raises ToolTimeout
  invalid_booking_response book_hall writes the booking but returns no booking_id
  calendar_fail            update_calendar fails once with a service error
  crash_at_call=N          the N-th tool call raises AgentCrash (hard crash)
  failure_rate=0.1         every call randomly returns a 503 (seeded, repeatable)

Speakers on 2027-01-20: S1-S5 available. On 2027-01-25 S3 is NOT available, so a
date change forces a speaker swap. Hall H2 is NOT available on 2027-01-25.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

from .errors import AgentCrash, ToolServiceError, ToolTimeout


@dataclass
class FailureConfig:
    timeout_before_write: bool = False
    timeout_after_success: bool = False
    invalid_booking_response: bool = False
    calendar_fail: bool = False
    crash_at_call: Optional[int] = None
    failure_rate: float = 0.0


HALLS = [
    {"hall_id": "H1", "name": "Grand Convention Hall", "capacity": 200, "price_inr": 65000, "blocked": []},
    {"hall_id": "H2", "name": "Tech Hub Auditorium", "capacity": 120, "price_inr": 48000, "blocked": ["2027-01-25"]},
    {"hall_id": "H3", "name": "Riverside Hall", "capacity": 80, "price_inr": 30000, "blocked": []},
    {"hall_id": "H4", "name": "Lakeview Conference Centre", "capacity": 110, "price_inr": 52000, "blocked": []},
    {"hall_id": "H5", "name": "Orchid Banquet Room", "capacity": 100, "price_inr": 50000, "blocked": []},
]

SPEAKERS = {
    "S1": {"name": "Dr. Asha Rao", "available": ["2027-01-20", "2027-01-25"]},
    "S2": {"name": "Vikram Shah", "available": ["2027-01-20", "2027-01-25"]},
    "S3": {"name": "Neha Kulkarni", "available": ["2027-01-20"]},
    "S4": {"name": "Rohan Mehta", "available": ["2027-01-20", "2027-01-25"]},
    "S5": {"name": "Priya Nair", "available": ["2027-01-20", "2027-01-25"]},
    "S6": {"name": "Arjun Desai", "available": ["2027-01-25"]},
    "S7": {"name": "Meera Joshi", "available": ["2027-01-21", "2027-01-25"]},
}


class ConferenceSim:
    def __init__(self, seed: int = 0, failures: Optional[FailureConfig] = None):
        self.rng = random.Random(seed)
        self.failures = failures or FailureConfig()
        self._fired: set[str] = set()
        self.call_count = 0
        self.call_log: list[dict] = []
        self.bookings: dict[str, dict] = {}
        self._idem: dict[str, str] = {}
        self.invitations: list[dict] = []
        self.calendar: list[dict] = []
        self._next_booking = 1

    # ---------------------------------------------------------------- internals
    def _fire_once(self, name: str) -> bool:
        if getattr(self.failures, name) and name not in self._fired:
            self._fired.add(name)
            return True
        return False

    def _tick(self, op: str, args: dict) -> None:
        self.call_count += 1
        self.call_log.append({"n": self.call_count, "op": op, "args": args})
        if self.failures.crash_at_call == self.call_count and "crash" not in self._fired:
            self._fired.add("crash")
            raise AgentCrash(f"simulated crash at tool call #{self.call_count}")
        if self.failures.failure_rate > 0 and self.rng.random() < self.failures.failure_rate:
            raise ToolServiceError("503 service temporarily unavailable")

    def _hall(self, hall_id: str) -> dict:
        for h in HALLS:
            if h["hall_id"] == hall_id:
                return h
        raise ToolServiceError(f"unknown hall_id '{hall_id}'")

    # -------------------------------------------------------------------- tools
    def search_halls(self, min_capacity: int = 0, max_price: Optional[int] = None) -> dict:
        self._tick("search_halls", {"min_capacity": min_capacity, "max_price": max_price})
        out = [
            {k: h[k] for k in ("hall_id", "name", "capacity", "price_inr")}
            for h in HALLS
            if h["capacity"] >= min_capacity and (max_price is None or h["price_inr"] <= max_price)
        ]
        return {"halls": out}

    def check_hall_availability(self, hall_id: str, date: str) -> dict:
        self._tick("check_hall_availability", {"hall_id": hall_id, "date": date})
        h = self._hall(hall_id)
        booked = any(b["hall_id"] == hall_id and b["date"] == date for b in self.bookings.values())
        return {"hall_id": hall_id, "date": date, "available": date not in h["blocked"] and not booked}

    def book_hall(self, hall_id: str, date: str, attendees: int, idempotency_key: Optional[str] = None) -> dict:
        self._tick("book_hall", {"hall_id": hall_id, "date": date, "attendees": attendees,
                                 "idempotency_key": idempotency_key})
        h = self._hall(hall_id)
        if attendees > h["capacity"]:
            raise ToolServiceError("attendees exceed hall capacity")
        if date in h["blocked"]:
            raise ToolServiceError("hall not available on that date")
        if idempotency_key and idempotency_key in self._idem:
            return dict(self.bookings[self._idem[idempotency_key]], deduplicated=True)
        if self._fire_once("timeout_before_write"):
            raise ToolTimeout("booking service timed out")
        booking_id = f"BK-{self._next_booking:04d}"
        self._next_booking += 1
        booking = {"booking_id": booking_id, "hall_id": hall_id, "date": date,
                   "attendees": attendees, "price_inr": h["price_inr"], "status": "confirmed"}
        self.bookings[booking_id] = booking
        if idempotency_key:
            self._idem[idempotency_key] = booking_id
        if self._fire_once("timeout_after_success"):
            raise ToolTimeout("booking service timed out")  # write HAPPENED, caller can't know
        if self._fire_once("invalid_booking_response"):
            return {"status": "ok"}  # incomplete response, no booking_id
        return dict(booking)

    def get_booking(self, booking_id: str) -> dict:
        self._tick("get_booking", {"booking_id": booking_id})
        if booking_id not in self.bookings:
            raise ToolServiceError(f"booking '{booking_id}' not found")
        return dict(self.bookings[booking_id])

    def check_speaker_availability(self, speaker_id: str, date: str) -> dict:
        self._tick("check_speaker_availability", {"speaker_id": speaker_id, "date": date})
        s = SPEAKERS.get(speaker_id)
        if not s:
            raise ToolServiceError(f"unknown speaker_id '{speaker_id}'")
        return {"speaker_id": speaker_id, "name": s["name"], "date": date,
                "available": date in s["available"]}

    def invite_speaker(self, speaker_id: str, date: str) -> dict:
        self._tick("invite_speaker", {"speaker_id": speaker_id, "date": date})
        s = SPEAKERS.get(speaker_id)
        if not s:
            raise ToolServiceError(f"unknown speaker_id '{speaker_id}'")
        if date not in s["available"]:
            raise ToolServiceError(f"{s['name']} is not available on {date}")
        inv = {"invitation_id": f"INV-{len(self.invitations) + 1:04d}",
               "speaker_id": speaker_id, "date": date, "status": "sent"}
        self.invitations.append(inv)
        return dict(inv)

    def update_calendar(self, title: str, date: str, hall_id: str, booking_id: str) -> dict:
        self._tick("update_calendar", {"title": title, "date": date,
                                       "hall_id": hall_id, "booking_id": booking_id})
        if self._fire_once("calendar_fail"):
            raise ToolServiceError("calendar service unavailable")
        ev = {"event_id": f"EV-{len(self.calendar) + 1:04d}", "title": title, "date": date,
              "hall_id": hall_id, "booking_id": booking_id}
        self.calendar.append(ev)
        return dict(ev)

    # ------------------------------------------- not agent tools: for PHOENIX / bench
    def list_bookings(self, hall_id: Optional[str] = None, date: Optional[str] = None) -> list[dict]:
        """Read-before-write lookup for the recovery layer (NOT exposed to the agent)."""
        return [dict(b) for b in self.bookings.values()
                if (hall_id is None or b["hall_id"] == hall_id) and (date is None or b["date"] == date)]

    def snapshot(self) -> dict:
        return {"bookings": list(self.bookings.values()), "invitations": list(self.invitations),
                "calendar": list(self.calendar), "tool_calls": self.call_count}

    def ground_truth(self, budget: int = 50000, capacity: int = 100, speakers: int = 5,
                     date: Optional[str] = None) -> dict:
        """Independent check of the real final state (what the benchmark scores on)."""
        valid = [b for b in self.bookings.values()
                 if b["price_inr"] <= budget
                 and self._hall(b["hall_id"])["capacity"] >= capacity
                 and (date is None or b["date"] == date)]
        keys = {(b["hall_id"], b["date"]) for b in self.bookings.values()}
        uniq_inv = {i["speaker_id"] for i in self.invitations}
        ok_date = {b["date"] for b in valid}
        calendar_ok = any(e["date"] in ok_date for e in self.calendar)
        res = {
            "booked_within_budget": len(valid) >= 1,
            "over_budget_bookings": sum(1 for b in self.bookings.values() if b["price_inr"] > budget),
            "duplicate_bookings": len(self.bookings) - len(keys),
            "speakers_invited": len(uniq_inv),
            "duplicate_invites": len(self.invitations) - len(uniq_inv),
            "calendar_updated": calendar_ok,
            "tool_calls": self.call_count,
        }
        res["task_success"] = (res["booked_within_budget"] and res["speakers_invited"] >= speakers
                               and res["calendar_updated"] and res["duplicate_bookings"] == 0
                               and res["over_budget_bookings"] == 0)
        return res
