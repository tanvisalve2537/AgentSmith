"""The LangGraph agent:  plan -> agent <-> tools -> finish.

    START -> plan -> agent --(tool calls)--> tools --> agent
                       |
                       +--(no tool calls)--> finish --(accepted)--> END
                                                |
                                                +--(rejected by verifier)--> agent
                       +--(step cap hit)--> limit --> END

The SAME graph runs in both modes. Only the `hooks` object differs:
baseline = no-op hooks, titanx = TITAN/PHOENIX/SENTINEL hooks.
"""
from __future__ import annotations

from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from .errors import AgentCrash
from .events import EventLog
from .hooks import Hooks
from .planner import make_plan
from .prompts import BASE_SYSTEM_PROMPT
from .textutil import message_text
from .timeout import call_with_timeout

MAX_FINAL_REJECTIONS = 2


class AgentState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    plan: dict
    steps: int
    tool_calls: int
    tokens: int
    status: str          # running | retry | completed | completed_unverified | step_limit
    final_answer: str
    rejections: int


def _trim(messages: list, window: int) -> list:
    """Simulates context pressure: keep only the last `window` messages (0 = keep all).
    Never starts with an orphan tool message (the OpenAI API rejects that)."""
    if window <= 0 or len(messages) <= window:
        return messages
    kept = messages[-window:]
    while kept and isinstance(kept[0], ToolMessage):
        kept = kept[1:]
    return kept


def _first_human_text(messages: list) -> str:
    for m in messages:
        if isinstance(m, HumanMessage):
            return str(m.content)
    return ""


def build_graph(*, llm: Any, tools: list, hooks: Hooks, events: EventLog, run_id: str, mode: str,
                max_steps: int, context_window: int, plan_with_llm: bool, checkpointer: Any = None,
                llm_timeout: float = 0.0):
    llm_with_tools = llm.bind_tools(tools, parallel_tool_calls=False)
    tool_map = {t.name: t for t in tools}

    # ------------------------------------------------------------------ nodes
    def plan_node(state: AgentState, config) -> dict:
        task = _first_human_text(state["messages"])
        plan, tokens = make_plan(task, llm if plan_with_llm else None)
        events.log(run_id, mode, "plan_created", {"plan": plan.model_dump(), "tokens": tokens})
        return {"plan": plan.model_dump(), "tokens": state.get("tokens", 0) + tokens}

    def agent_node(state: AgentState, config) -> dict:
        system = BASE_SYSTEM_PROMPT
        extra = hooks.memory_block(state)
        if extra:
            system += "\n\n" + extra
        window = _trim(state["messages"], context_window)
        ai: AIMessage = call_with_timeout(
            lambda: llm_with_tools.invoke([SystemMessage(content=system)] + window, config), llm_timeout)
        used = int((getattr(ai, "usage_metadata", None) or {}).get("total_tokens", 0))
        events.log(run_id, mode, "llm_call", {
            "step": state.get("steps", 0) + 1,
            "tokens": used,
            "tool_calls": [
                {"name": c["name"], "args": c["args"]}
                for c in (ai.tool_calls or [])
            ],
            "text": message_text(ai)[:500],
            "response_metadata": getattr(ai, "response_metadata", {}),
            "additional_kwargs": getattr(ai, "additional_kwargs", {}),
            "invalid_tool_calls": getattr(ai, "invalid_tool_calls", [])
        })
        
        return {
            "messages": [ai],
            "steps": state.get("steps", 0) + 1,
            "tokens": state.get("tokens", 0) + used
        }

    def route_after_agent(state: AgentState) -> str:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools" if state.get("steps", 0) < max_steps else "limit"
        return "finish"

    def tools_node(state: AgentState, config) -> dict:
        last = state["messages"][-1]
        out: list[ToolMessage] = []
        for call in last.tool_calls:
            name, args = call["name"], dict(call["args"])
            events.log(run_id, mode, "tool_call_requested", {"name": name, "args": args})
            decision = hooks.pre_tool(name, args, state)
            if not decision.allow:
                content = f"BLOCKED by policy: {decision.reason}"
                events.log(run_id, mode, "tool_blocked", {"name": name, "args": args, "reason": decision.reason})
                out.append(ToolMessage(content=content, tool_call_id=call["id"], name=name))
                continue
            tool = tool_map.get(name)
            if tool is None:
                out.append(ToolMessage(content=f"ERROR: unknown tool '{name}'", tool_call_id=call["id"], name=name))
                continue
            try:
                result = tool.invoke(args, config=config)
                content = str(result)
                events.log(run_id, mode, "tool_result", {"name": name, "args": args, "result": content})
                hooks.post_tool(name, args, content, None, state)
            except AgentCrash:
                events.log(run_id, mode, "run_crashed", {"during_tool": name, "args": args})
                raise  # a crash is not a tool error: let the runner handle it
            except Exception as exc:  # noqa: BLE001 - tool errors become messages
                content = f"ERROR ({type(exc).__name__}): {exc}"
                replacement = hooks.on_error(name, args, exc, state)
                if replacement is not None:
                    content = replacement
                events.log(run_id, mode, "tool_error", {"name": name, "args": args,
                                                         "error": f"{type(exc).__name__}: {exc}",
                                                         "shown_to_agent": content})
                hooks.post_tool(name, args, None, exc, state)
            out.append(ToolMessage(content=content, tool_call_id=call["id"], name=name))
        return {"messages": out, "tool_calls": state.get("tool_calls", 0) + len(last.tool_calls)}

    def finish_node(state: AgentState, config) -> dict:
        answer = message_text(state["messages"][-1])
        decision = hooks.check_final(answer, state)
        rejections = state.get("rejections", 0)
        events.log(run_id, mode, "final_check", {"allowed": decision.allow, "reason": decision.reason,
                                                 "answer": answer[:500]})
        if decision.allow:
            return {"status": "completed", "final_answer": answer}
        if rejections >= MAX_FINAL_REJECTIONS:
            return {"status": "completed_unverified", "final_answer": answer}
        note = ("Completion rejected by the verifier: " + decision.reason +
                " Continue the task and fix this before finishing.")
        return {"status": "retry", "rejections": rejections + 1,
                "messages": [HumanMessage(content=note)]}

    def route_after_finish(state: AgentState) -> str:
        return "agent" if state.get("status") == "retry" else END

    def limit_node(state: AgentState, config) -> dict:
        return {"status": "step_limit", "final_answer": "Stopped: step limit reached."}

    # ------------------------------------------------------------------ graph
    g = StateGraph(AgentState)
    g.add_node("plan", plan_node)
    g.add_node("agent", agent_node)
    g.add_node("tools", tools_node)
    g.add_node("finish", finish_node)
    g.add_node("limit", limit_node)
    g.add_edge(START, "plan")
    g.add_edge("plan", "agent")
    g.add_conditional_edges("agent", route_after_agent, {"tools": "tools", "finish": "finish", "limit": "limit"})
    g.add_edge("tools", "agent")
    g.add_conditional_edges("finish", route_after_finish, {"agent": "agent", END: END})
    g.add_edge("limit", END)
    return g.compile(checkpointer=checkpointer)
