"""Central settings, read from environment variables (or a .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

try:  # python-dotenv is optional
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


def _flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    llm_provider: str              # openai (also any OpenAI-compatible URL) | gemini
    openai_model: str
    temperature: Optional[float]
    max_steps: int                 # max LLM turns per run (safety cap, same for both modes)
    context_window_messages: int   # 0 = unlimited. >0 keeps only the last N messages
    plan_with_llm: bool            # planner uses the LLM (True) or regex only (False)
    event_db: str                  # SQLite file for the shared event log
    langfuse_enabled: bool
    llm_timeout: float             # seconds per model call, 0 = no limit
    thinking_level: Optional[str]  # optional: minimal | low | medium | high (Gemini 3+)


def get_settings() -> Settings:
    temp_raw = os.getenv("TEMPERATURE", "0").strip().lower()
    temperature = None if temp_raw in ("", "none") else float(temp_raw)
    return Settings(
        llm_provider=os.getenv("LLM_PROVIDER", "openai").strip().lower(),
        openai_model=os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=temperature,
        max_steps=int(os.getenv("MAX_STEPS", "40")),
        context_window_messages=int(os.getenv("CONTEXT_WINDOW_MESSAGES", "0")),
        plan_with_llm=_flag("PLAN_WITH_LLM", True),
        event_db=os.getenv("EVENT_DB", "data/titanx.db"),
        langfuse_enabled=bool(
            os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")
        ),
        llm_timeout=float(os.getenv("LLM_TIMEOUT", "120")),
        thinking_level=(os.getenv("LLM_THINKING_LEVEL") or None),
    )
