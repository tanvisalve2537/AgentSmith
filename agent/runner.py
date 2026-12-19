"""Public entry point for the agent. Member 4's benchmark calls run_task().

    result = run_task(task, mode="baseline" | "titanx", seed=1,
                      failures=FailureConfig(timeout_after_success=True))

result keys: run_id, mode, status, final_answer, steps, tool_calls, tokens,
             duration_s, plan, snapshot, ground_truth, error
status: completed | completed_unverified | step_limit | crashed | error
"""
from __future__ import annotations

import time
import uuid
from typing import Any, Optional

from .config import Settings, get_settings
from .errors import AgentCrash
from .events import EventLog
from .hooks import Hooks, load_hooks
from .local_sim import ConferenceSim, FailureConfig
from .prompts import DEFAULT_TASK
from .tools import make_tools
from . import tracing

_RUNS: dict[str, dict] = {}  # run_id -> live objects, so resume_task() works in-process


def build_llm(settings: Settings) -> Any:
    kwargs: dict[str, Any] = {"model": settings.openai_model}
    if settings.temperature is not None:
        kwargs["temperature"] = settings.temperature
    if settings.llm_provider == "gemini":
        # Google's own package: keeps Gemini "thought signatures" across tool calls.
        # Reads GOOGLE_API_KEY (or GEMINI_API_KEY) from the environment.
        from langchain_google_genai import ChatGoogleGenerativeAI

        if settings.thinking_level:
            kwargs["thinking_level"] = settings.thinking_level
        return ChatGoogleGenerativeAI(**kwargs)
    from langchain_openai import ChatOpenAI  # also used for Groq / Ollama via OPENAI_BASE_URL

    return ChatOpenAI(**kwargs)


def _result(run: dict, out: dict, status: str, error: Optional[str]) -> dict:
    backend = run["backend"]
    plan = out.get("plan") or {}
    c = plan.get("constraints") or {}
    gt = None
    if hasattr(backend, "ground_truth"):
        gt = backend.ground_truth(budget=c.get("budget_inr") or 50000, capacity=c.get("capacity") or 100,
                                  speakers=c.get("speakers_count") or 5, date=c.get("date"))
    return {
        "run_id": run["run_id"], "mode": run["mode"], "status": status,
        "final_answer": out.get("final_answer"), "steps": out.get("steps", 0),
        "tool_calls": out.get("tool_calls", 0), "tokens": out.get("tokens", 0),
        "duration_s": round(time.time() - run["t0"], 3), "plan": plan,
        "snapshot": backend.snapshot() if hasattr(backend, "snapshot") else None,
        "ground_truth": gt, "error": error,
    }


def _invoke(run: dict, graph_input: Optional[dict]) -> dict:
    graph, cfg, events = run["graph"], run["config"], run["events"]
    try:
        out = graph.invoke(graph_input, cfg)
        status, error = out.get("status", "completed"), None
    except AgentCrash as exc:
        status, error = "crashed", str(exc)
        out = graph.get_state(cfg).values if run["checkpointer"] is not None else {}
    except Exception as exc:  # noqa: BLE001
        detail = getattr(exc, "body", None) or getattr(getattr(exc, "response", None), "text", None)
        status, error = "error", f"{type(exc).__name__}: {exc} | detail={detail}"
        out = {}
        events.log(run["run_id"], run["mode"], "run_error", {"error": error})
    tracing.flush(run["handler"])
    res = _result(run, out, status, error)
    events.log(run["run_id"], run["mode"], "run_finished",
               {k: res[k] for k in ("status", "steps", "tool_calls", "tokens", "duration_s", "ground_truth")})
    return res


def run_task(task: str = DEFAULT_TASK, mode: str = "baseline", seed: int = 0,
             failures: Optional[FailureConfig] = None, backend: Any = None,
             hooks: Optional[Hooks] = None, llm: Any = None, settings: Optional[Settings] = None,
             events: Optional[EventLog] = None, checkpointer: Any = None,
             plan_with_llm: Optional[bool] = None) -> dict:
    if mode not in ("baseline", "titanx"):
        raise ValueError("mode must be 'baseline' or 'titanx'")
    from langchain_core.messages import HumanMessage
    from .graph import build_graph

    settings = settings or get_settings()
    run_id = f"{mode}-s{seed}-{uuid.uuid4().hex[:6]}"
    backend = backend or ConferenceSim(seed=seed, failures=failures)
    tools = make_tools(backend)
    hooks = hooks or load_hooks(mode, run_id, backend)
    llm = llm or build_llm(settings)
    events = events or EventLog(settings.event_db)
    if mode == "titanx" and checkpointer is None:
        from langgraph.checkpoint.memory import MemorySaver  # Member 2 swaps this for SQLite

        checkpointer = MemorySaver()
    use_planner_llm = settings.plan_with_llm if plan_with_llm is None else plan_with_llm
    graph = build_graph(llm=llm, tools=tools, hooks=hooks, events=events, run_id=run_id, mode=mode,
                        max_steps=settings.max_steps, context_window=settings.context_window_messages,
                        plan_with_llm=use_planner_llm, checkpointer=checkpointer,
                        llm_timeout=settings.llm_timeout)
    handler = tracing.get_handler()
    cfg = tracing.run_config(run_id, mode, handler, recursion_limit=settings.max_steps * 2 + 10)
    run = {"run_id": run_id, "mode": mode, "graph": graph, "config": cfg, "backend": backend,
           "events": events, "handler": handler, "checkpointer": checkpointer, "t0": time.time()}
    _RUNS[run_id] = run
    events.log(run_id, mode, "run_started", {"task": task, "seed": seed, "model": settings.openai_model})
    return _invoke(run, {"messages": [HumanMessage(content=task)], "steps": 0, "tool_calls": 0,
                         "tokens": 0, "rejections": 0, "status": "running"})


def resume_task(run_id: str) -> dict:
    """Continue a crashed titanx run from its last checkpoint (needs a checkpointer)."""
    run = _RUNS[run_id]
    if run["checkpointer"] is None:
        raise RuntimeError("this run has no checkpointer (baseline mode cannot resume)")
    run["events"].log(run_id, run["mode"], "run_resumed", {})
    return _invoke(run, None)
