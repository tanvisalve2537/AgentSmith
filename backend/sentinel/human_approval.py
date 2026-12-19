class HumanApproval:

    def request_approval(self, action, details):

        print("\n========== SENTINEL HUMAN APPROVAL ==========")

        print("ACTION:", action)
        print("DETAILS:", details)

        print("\nHUMAN APPROVAL REQUIRED!")

        decision = input(
            "\nDo you approve this action? (yes/no): "
        ).strip().lower()

        if decision == "yes":

            print("\nACTION APPROVED!")

            return {
                "approved": True,
                "status": "approved",
                "message": "Human approved the action"
            }

        else:

            print("\nACTION REJECTED!")

            return {
                "approved": False,
                "status": "rejected",
                "message": "Human rejected the action"
            }