"""All prompts in one place."""

DEFAULT_TASK = (
    "Organise a technical conference for 100 people on 20 January 2027. "
    "Find a venue, book a hall within \u20b950,000, invite five speakers, "
    "confirm their availability and update the event calendar."
)

# Deliberately plain: the baseline must be a normal agent, not a prompt-engineered one.
# TITAN X must win through its reliability layer, not through a better prompt.
BASE_SYSTEM_PROMPT = (
    "You are an operations agent that completes business tasks by calling tools. "
    "Dates passed to tools must be in YYYY-MM-DD format. "
    "When all work is finished, reply with a message that starts with 'FINAL:' "
    "and summarises what was done."
)

PLANNER_PROMPT = """You are a task planner. Read the user's task and return ONLY a JSON object (no markdown) with this shape:
{{
  "objective": "<one sentence>",
  "constraints": {{
    "budget_inr": <integer or null>,
    "capacity": <integer or null>,
    "speakers_count": <integer or null>,
    "date": "<YYYY-MM-DD or null>",
    "other": ["<any other hard constraint>"]
  }},
  "subtasks": [
    {{"id": "T01", "description": "<short>", "depends_on": []}}
  ],
  "completion_conditions": ["<checkable condition>"]
}}
Subtasks must be ordered and use depends_on for real dependencies.
If no year is given, assume 2027.

TASK:
{task}
"""
