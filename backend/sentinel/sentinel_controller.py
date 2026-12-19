from sentinel.budget_guard import BudgetGuard
from sentinel.date_guard import DateGuard
from sentinel.human_approval import HumanApproval
from sentinel.policy_validator import PolicyValidator


class SentinelController:

    def __init__(self):

        self.budget_guard = BudgetGuard()

        self.date_guard = DateGuard()

        self.human_approval = HumanApproval()

        self.policy_validator = PolicyValidator()

    def authorize_action(
        self,
        action,
        amount=None,
        maximum_budget=None,
        requested_date=None,
        start_date=None,
        end_date=None
    ):

        print("\n========== SENTINEL CONTROLLER ==========")

        print("CHECKING ACTION:", action)

        # STEP 1: Check action policy

        policy = self.policy_validator.validate_action(action)

        if policy["decision"] == "BLOCK":

            return {
                "authorized": False,
                "reason": "Action blocked by policy"
            }

        # STEP 2: Check budget if required

        if amount is not None or maximum_budget is not None:

            if amount is None or maximum_budget is None:
                return {
                    "authorized": False,
                    "reason": "Incomplete budget information"
                }

            budget = self.budget_guard.check_budget(
                amount,
                maximum_budget
            )

            if not budget["allowed"]:
                return {
                    "authorized": False,
                    "reason": budget["reason"]
                }

        # STEP 3: Check date if required

        date_values = [
            requested_date,
            start_date,
            end_date
        ]

        if any(value is not None for value in date_values):

            if not all(value is not None for value in date_values):
                return {
                    "authorized": False,
                    "reason": "Incomplete date information"
                }

            try:
                date_result = self.date_guard.check_date(
                    requested_date,
                    start_date,
                    end_date
                )

            except ValueError:
                return {
                    "authorized": False,
                    "reason": "Invalid date format"
                }

            if not date_result["allowed"]:
                return {
                    "authorized": False,
                    "reason": date_result["reason"]
                }

        # STEP 4: Request human approval if required

        if policy["decision"] == "REQUIRES_APPROVAL":

            approval = self.human_approval.request_approval(
                action,
                {
                    "amount": amount,
                    "requested_date": requested_date
                }
            )

            if not approval["approved"]:
                return {
                    "authorized": False,
                    "reason": "Human rejected the action"
                }

        # STEP 5: Authorize action

        print("\nSENTINEL: ACTION AUTHORIZED!")

        return {
            "authorized": True,
            "action": action,
            "message": "All safety checks passed"
        }