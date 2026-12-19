"""TITAN X - Member 1: the agent. Public API: run_task, resume_task, FailureConfig."""
from .local_sim import ConferenceSim, FailureConfig  # noqa: F401
from .prompts import DEFAULT_TASK  # noqa: F401


def run_task(*args, **kwargs):
    from .runner import run_task as _run

    return _run(*args, **kwargs)


def resume_task(*args, **kwargs):
    from .runner import resume_task as _resume

    return _resume(*args, **kwargs)
