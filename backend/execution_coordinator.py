import uuid
from datetime import datetime, timezone


class GoalManager:

    def __init__(self):
        self.goals = {}

    # Create a new goal
    def create_goal(self, objective, constraints=None):

        goal_id = str(uuid.uuid4())

        goal = {
            "goal_id": goal_id,
            "objective": objective,
            "constraints": constraints.copy() if constraints else {},
            "original_constraints": constraints.copy() if constraints else {},
            "status": "PENDING",
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        self.goals[goal_id] = goal

        print(f"GOAL CREATED: {goal_id}")

        return goal

    # Retrieve an existing goal
    def get_goal(self, goal_id):

        goal = self.goals.get(goal_id)

        if goal is None:
            return {
                "status": "NOT_FOUND",
                "message": "Goal does not exist"
            }

        return goal

    # Update an existing goal
    def update_goal(self, goal_id, updates):

        goal = self.goals.get(goal_id)

        if goal is None:
            return {
                "status": "NOT_FOUND",
                "message": "Goal does not exist"
            }

        if "objective" in updates:
            goal["objective"] = updates["objective"]

        if "constraints" in updates:
            goal["constraints"].update(updates["constraints"])

        print(f"GOAL UPDATED: {goal_id}")

        return goal

    # Update goal execution status
    def update_status(self, goal_id, new_status):

        goal = self.goals.get(goal_id)

        if goal is None:
            return {
                "status": "NOT_FOUND",
                "message": "Goal does not exist"
            }

        allowed_statuses = [
            "PENDING",
            "IN_PROGRESS",
            "COMPLETED",
            "FAILED",
            "BLOCKED"
        ]

        if new_status not in allowed_statuses:
            return {
                "status": "INVALID_STATUS",
                "message": "Invalid goal status"
            }

        goal["status"] = new_status

        print(f"GOAL STATUS UPDATED: {new_status}")

        return goal

    # Compare original constraints with current constraints
    def compare_constraints(self, goal_id):

        goal = self.goals.get(goal_id)

        if goal is None:
            return {
                "status": "NOT_FOUND",
                "message": "Goal does not exist"
            }

        original = goal["original_constraints"]
        current = goal["constraints"]

        violations = {}

        all_keys = set(original.keys()) | set(current.keys())

        for key in all_keys:

            original_value = original.get(key)
            current_value = current.get(key)

            if original_value != current_value:

                violations[key] = {
                    "original": original_value,
                    "current": current_value
                }

        if violations:

            return {
                "status": "VIOLATION_DETECTED",
                "violations": violations
            }

        return {
            "status": "ALL_CONSTRAINTS_PRESERVED",
            "violations": {}
        }