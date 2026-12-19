"""Exceptions shared by the agent, the simulator and the reliability layers."""


class ToolTimeout(Exception):
    """A tool call did not return in time. The outcome is UNKNOWN: the
    operation may or may not have happened on the service side."""


class ToolServiceError(Exception):
    """A tool call failed with a normal service-side error (503, invalid input...)."""


class AgentCrash(Exception):
    """Simulated hard crash of the agent process. The graph deliberately does
    NOT catch this; the runner does, so a checkpoint can be used to resume."""


class LLMTimeout(Exception):
    """The language model did not answer within LLM_TIMEOUT seconds."""
