"""THE CONTRACT between Member 1's agent and Members 2 and 3.

The agent calls these hooks at fixed points. In `baseline` mode every hook is a
no-op. In `titanx` mode the agent auto-loads (if the package exists):

    titan.hooks.TitanHooks        (Member 2)
    phoenix.hooks.PhoenixHooks    (Member 3)
    sentinel.hooks.SentinelHooks  (Member 3)

Each is a subclass of Hooks, constructed as  Cls(run_id=..., backend=...).
Only override the methods you need.
"""
from __future__ import annotations

import importlib
import logging
from dataclasses import dataclass
from typing import Any, Optional

log = logging.getLogger("titanx.hooks")


@dataclass
class Decision:
    allow: bool = True
    reason: str = ""


class Hooks:
    """Default = do nothing (this is exactly the baseline agent)."""

    def memory_block(self, state: dict) -> str:
        """Text appended to the system prompt every turn (TITAN: plan + constraints)."""
        return ""

    def pre_tool(self, name: str, args: dict, state: dict) -> Decision:
        """Called before a tool runs. Return Decision(False, reason) to BLOCK it
        (SENTINEL: budget violation, duplicate call, wrong date...)."""
        return Decision()

    def post_tool(self, name: str, args: dict, result: Optional[str], error: Optional[Exception],
                  state: dict) -> None:
        """Called after every tool call, success or error (TITAN: track status)."""

    def on_error(self, name: str, args: dict, error: Exception, state: dict) -> Optional[str]:
        """Called when a tool raised. Return a string to REPLACE the error message the
        agent sees (PHOENIX: 'status unknown, existing booking BK-0001 found'),
        or None to keep the default. May also retry the call itself."""
        return None

    def check_final(self, answer: str, state: dict) -> Decision:
        """Called when the agent says it is done. Return Decision(False, reason) to
        reject the completion claim (SENTINEL: verify against real state)."""
        return Decision()


class CompositeHooks(Hooks):
    def __init__(self, hooks: list[Hooks]):
        self.hooks = hooks

    def memory_block(self, state):
        return "\n\n".join(b for b in (h.memory_block(state) for h in self.hooks) if b)

    def pre_tool(self, name, args, state):
        for h in self.hooks:
            d = h.pre_tool(name, args, state)
            if not d.allow:
                return d
        return Decision()

    def post_tool(self, name, args, result, error, state):
        for h in self.hooks:
            h.post_tool(name, args, result, error, state)

    def on_error(self, name, args, error, state):
        for h in self.hooks:
            msg = h.on_error(name, args, error, state)
            if msg is not None:
                return msg
        return None

    def check_final(self, answer, state):
        for h in self.hooks:
            d = h.check_final(answer, state)
            if not d.allow:
                return d
        return Decision()


_OPTIONAL = (("titan.hooks", "TitanHooks"),
             ("phoenix.hooks", "PhoenixHooks"),
             ("sentinel.hooks", "SentinelHooks"))


def load_hooks(mode: str, run_id: str, backend: Any) -> Hooks:
    if mode != "titanx":
        return Hooks()
    found: list[Hooks] = []
    for module, cls in _OPTIONAL:
        try:
            found.append(getattr(importlib.import_module(module), cls)(run_id=run_id, backend=backend))
        except ModuleNotFoundError as e:
            if e.name not in (module, module.split(".")[0]):
                raise  # a real bug inside their module: don't hide it
            log.warning("%s not found yet - running titanx mode without it", module)
    return CompositeHooks(found) if found else Hooks()
