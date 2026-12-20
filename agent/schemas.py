"""Plan / constraint models. Member 2 (TITAN) stores and updates these."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class Constraints(BaseModel):
    budget_inr: Optional[int] = None
    capacity: Optional[int] = None
    speakers_count: Optional[int] = None
    date: Optional[str] = None  # ISO: YYYY-MM-DD
    other: list[str] = Field(default_factory=list)


class Subtask(BaseModel):
    id: str
    description: str
    depends_on: list[str] = Field(default_factory=list)
    # pending | in_progress | success | failed | unknown   (TITAN updates this)
    status: str = "pending"


class Plan(BaseModel):
    objective: str
    constraints: Constraints
    subtasks: list[Subtask]
    completion_conditions: list[str] = Field(default_factory=list)

    def summary(self) -> str:
        c = self.constraints
        lines = [
            f"OBJECTIVE: {self.objective}",
            "CONSTRAINTS (must never be violated):",
            f"- budget_inr: {c.budget_inr}",
            f"- capacity: {c.capacity}",
            f"- speakers_count: {c.speakers_count}",
            f"- date: {c.date}",
        ]
        lines += [f"- {o}" for o in c.other]
        lines.append("SUBTASKS:")
        lines += [f"- {s.id} [{s.status}] {s.description}" for s in self.subtasks]
        if self.completion_conditions:
            lines.append("DONE WHEN:")
            lines += [f"- {x}" for x in self.completion_conditions]
        return "\n".join(lines)
