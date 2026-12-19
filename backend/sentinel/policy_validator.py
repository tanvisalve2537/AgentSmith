class PolicyValidator:

    def __init__(self):

       self.policies = {
    "READ_INVOICE": "ALLOW",
    "VIEW_CUSTOMER": "ALLOW",
    "PREPARE_PAYMENT": "ALLOW",
    "DELETE_FINANCIAL_RECORDS": "BLOCK",
    "MAKE_PAYMENT": "REQUIRES_APPROVAL",
    "BOOK_HALL": "REQUIRES_APPROVAL"
}

    def validate_action(self, action):

        print("\n========== SENTINEL POLICY VALIDATOR ==========")

        print("REQUESTED ACTION:", action)

        # Find the action in the policy
        policy = self.policies.get(action, "BLOCK")

        if policy == "ALLOW":

            print("POLICY: ACTION ALLOWED")

            return {
                "allowed": True,
                "decision": "ALLOW",
                "reason": "Action is permitted by policy"
            }

        elif policy == "REQUIRES_APPROVAL":

            print("POLICY: HUMAN APPROVAL REQUIRED")

            return {
                "allowed": False,
                "decision": "REQUIRES_APPROVAL",
                "reason": "Human approval is required"
            }

        else:

            print("POLICY: ACTION BLOCKED")

            return {
                "allowed": False,
                "decision": "BLOCK",
                "reason": "Action is not permitted"
            }