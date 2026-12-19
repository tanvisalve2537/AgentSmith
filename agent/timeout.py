"""Hard time limit for a model call, independent of any library's own timeout settings."""
from __future__ import annotations

import contextvars
import threading
from typing import Any, Callable

from .errors import LLMTimeout


def call_with_timeout(fn: Callable[[], Any], seconds: float) -> Any:
    if not seconds or seconds <= 0:
        return fn()
    box: dict[str, Any] = {}
    ctx = contextvars.copy_context()  # keeps tracing context inside the worker thread

    def target() -> None:
        try:
            box["value"] = ctx.run(fn)
        except BaseException as exc:  # noqa: BLE001 - re-raised in the caller
            box["error"] = exc

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        raise LLMTimeout(f"model call did not answer within {seconds:g}s")
    if "error" in box:
        raise box["error"]
    return box["value"]
