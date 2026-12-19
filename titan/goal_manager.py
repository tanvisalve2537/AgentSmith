
import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


class GoalManager:

    def __init__(self, file_path=None):

        if file_path is None:
            project_folder = Path(__file__).resolve().parent.parent
            file_path = project_folder / "data" / "goals.json"

        self.file_path = Path(file_path)

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.goal_data = self._load_goals()

    def _load_goals(self):

        if not self.file_path.exists():
            return {}

        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                data = json.load(file)

        except json.JSONDecodeError as error:
            raise ValueError("Goal file is corrupted.") from error

        if not isinstance(data, dict):
            raise ValueError("Invalid goal file format.")

        return data

    def _save_goals(self):

        temp_path = self.file_path.with_suffix(".tmp")

        try:
            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(self.goal_data, file, indent=4)

            temp_path.replace(self.file_path)

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def create_goal(self, original_instruction, constraints=None):

        if not isinstance(original_instruction, str) or not original_instruction.strip():
            raise ValueError("Original instruction cannot be empty.")

        if constraints is None:
            constraints = {}

        if not isinstance(constraints, dict):
            raise ValueError("Constraints must be a dictionary.")

        goal_id = str(uuid4())

        now = datetime.now(timezone.utc).isoformat()

        goal = {
            "goal_id": goal_id,
            "original_instruction": original_instruction,
            "current_instruction": original_instruction,
            "constraints": constraints,
            "version": 1,
            "history": [
                {
                    "version": 1,
                    "instruction": original_instruction,
                    "constraints": constraints,
                    "updated_at": now
                }
            ],
            "created_at": now,
            "updated_at": now
        }

        self.goal_data[goal_id] = goal

        self._save_goals()

        return goal

    def get_goal(self, goal_id):

        return self.goal_data.get(goal_id)

    def update_goal(self, goal_id, new_instruction, new_constraints=None):

        if goal_id not in self.goal_data:
            raise ValueError("Goal not found.")

        if not isinstance(new_instruction, str) or not new_instruction.strip():
            raise ValueError("New instruction cannot be empty.")

        goal = self.goal_data[goal_id]

        if new_constraints is None:
            new_constraints = goal["constraints"].copy()

        if not isinstance(new_constraints, dict):
            raise ValueError("Constraints must be a dictionary.")

        if (
            new_instruction == goal["current_instruction"]
            and new_constraints == goal["constraints"]
        ):
            return {
                "changed": False,
                "message": "No changes detected.",
                "affected_constraints": []
            }

        affected_constraints = self.compare_constraints(
            goal["constraints"],
            new_constraints
        )

        goal["version"] += 1
        goal["current_instruction"] = new_instruction
        goal["constraints"] = new_constraints
        goal["updated_at"] = datetime.now(timezone.utc).isoformat()

        goal["history"].append({
            "version": goal["version"],
            "instruction": new_instruction,
            "constraints": new_constraints,
            "updated_at": goal["updated_at"]
        })

        self._save_goals()

        return {
            "changed": True,
            "version": goal["version"],
            "affected_constraints": affected_constraints,
            "goal": goal
        }

    def compare_constraints(self, old_constraints, new_constraints):

        changes = []

        all_keys = set(old_constraints) | set(new_constraints)

        for key in all_keys:

            old_value = old_constraints.get(key)
            new_value = new_constraints.get(key)

            if old_value != new_value:

                changes.append({
                    "constraint": key,
                    "old_value": old_value,
                    "new_value": new_value
                })

        return changes

    def get_goal_history(self, goal_id):

        if goal_id not in self.goal_data:
            raise ValueError("Goal not found.")

        return self.goal_data[goal_id]["history"]
