"""Langfuse tracing. Does nothing (no crash) when keys are not set.

Every LLM call and tool call made through the LangChain callback system becomes a
span in one trace per run. Runs are tagged with the mode (baseline / titanx) and
grouped by session = run_id, so Langfuse can compare token use and cost per mode.
"""
from __future__ import annotations

import os
from typing import Any, Optional


def tracing_enabled() -> bool:
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


def get_handler() -> Optional[Any]:
    if not tracing_enabled():
        return None
    try:  # Langfuse SDK v3
        from langfuse.langchain import CallbackHandler
    except ImportError:
        try:  # Langfuse SDK v2
            from langfuse.callback import CallbackHandler
        except ImportError:
            return None
    return CallbackHandler()


def run_config(run_id: str, mode: str, handler: Optional[Any], recursion_limit: int) -> dict:
    cfg: dict[str, Any] = {
        "run_name": f"titanx-{mode}",
        "recursion_limit": recursion_limit,
        "configurable": {"thread_id": run_id},
        "metadata": {"langfuse_session_id": run_id, "langfuse_tags": [mode, "titanx"], "mode": mode},
    }
    if handler is not None:
        cfg["callbacks"] = [handler]
    return cfg


def flush(handler: Optional[Any]) -> None:
    if handler is None:
        return
    try:
        from langfuse import get_client  # v3
        get_client().flush()
        return
    except Exception:
        pass
    try:  # v2
        handler.flush()
    except Exception:
        pass
