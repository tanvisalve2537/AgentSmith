class BudgetGuard:

    def check_budget(self, amount, maximum_budget):

        print("\n========== SENTINEL BUDGET GUARD ==========")

        print("Requested Amount:", amount)
        print("Maximum Budget:", maximum_budget)

        if amount <= 0:
            return {
                "allowed": False,
                "reason": "Invalid amount"
            }

        if amount > maximum_budget:

            print("BUDGET EXCEEDED!")

            return {
                "allowed": False,
                "reason": "Requested amount exceeds maximum budget"
            }

        print("BUDGET APPROVED!")

        return {
            "allowed": True,
            "reason": "Within budget"
        }