"""LangChain tools that wrap a backend (the simulator).

make_tool_functions(backend)  -> plain python callables (testable without LangChain)
make_tools(backend)           -> LangChain StructuredTool objects bound to those callables

Every tool returns a JSON string. Errors are raised as exceptions; the graph's tool
node turns them into messages (so the agent sees them like a real API error).
"""
from __future__ import annotations

import json
from typing import Any, Callable, Optional


def make_tool_functions(backend: Any) -> dict[str, tuple[Callable[..., str], str]]:
    def search_halls(min_capacity: int = 0, max_price: Optional[int] = None) -> str:
        return json.dumps(backend.search_halls(min_capacity, max_price))

    def check_hall_availability(hall_id: str, date: str) -> str:
        return json.dumps(backend.check_hall_availability(hall_id, date))

    def book_hall(hall_id: str, date: str, attendees: int, idempotency_key: Optional[str] = None) -> str:
        return json.dumps(backend.book_hall(hall_id, date, attendees, idempotency_key))

    def get_booking(booking_id: str) -> str:
        return json.dumps(backend.get_booking(booking_id))

    def check_speaker_availability(speaker_id: str, date: str) -> str:
        return json.dumps(backend.check_speaker_availability(speaker_id, date))

    def invite_speaker(speaker_id: str, date: str) -> str:
        return json.dumps(backend.invite_speaker(speaker_id, date))

    def update_calendar(title: str, date: str, hall_id: str, booking_id: str) -> str:
        return json.dumps(backend.update_calendar(title, date, hall_id, booking_id))

    return {
        "search_halls": (search_halls,
            "Search conference halls. Optional filters: min_capacity (people) and max_price (INR). "
            "Returns hall_id, name, capacity, price_inr."),
        "check_hall_availability": (check_hall_availability,
            "Check whether a hall is free on a date (YYYY-MM-DD)."),
        "book_hall": (book_hall,
            "Book a hall for a date (YYYY-MM-DD) and number of attendees. Returns a booking with booking_id. "
            "Optional idempotency_key makes repeated calls safe."),
        "get_booking": (get_booking, "Look up a booking by booking_id."),
        "check_speaker_availability": (check_speaker_availability,
            "Check if a speaker (S1..S7) is available on a date (YYYY-MM-DD)."),
        "invite_speaker": (invite_speaker,
            "Send an invitation to a speaker (S1..S7) for a date (YYYY-MM-DD)."),
        "update_calendar": (update_calendar,
            "Add the conference to the event calendar (title, date YYYY-MM-DD, hall_id, booking_id)."),
    }


def make_tools(backend: Any) -> list:
    from langchain_core.tools import StructuredTool

    return [StructuredTool.from_function(func=fn, name=name, description=desc)
            for name, (fn, desc) in make_tool_functions(backend).items()]
