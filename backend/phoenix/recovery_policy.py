class RecoveryPolicy:

    def __init__(self):

        # Each failure type must have its correct action.
        self.failure_actions = {
            "TIMEOUT": "CHECK_OPERATION_STATUS",

            "AUTHENTICATION_ERROR": "STOP_AND_REQUEST_AUTH",

            "INVALID_INPUT": "CORRECT_INPUT",

            "SERVICE_UNAVAILABLE": "RETRY_WITH_BACKOFF",

            "SERVER_ERROR": "RETRY_IF_SAFE",

            "UNKNOWN_ERROR": "REQUEST_HUMAN_INTERVENTION"
        }

    def evaluate(self, failure):

        failure_type = failure.get("type")
        action = failure.get("action")

        # Check whether failure information is complete.
        if not failure_type or not action:
            return {
                "allowed": False,
                "decision": "BLOCK",
                "reason": "Invalid failure information"
            }

        # Check whether the failure type is recognized.
        if failure_type not in self.failure_actions:
            return {
                "allowed": False,
                "decision": "BLOCK",
                "reason": "Unknown failure type"
            }

        # Check whether the action matches the failure type.
        expected_action = self.failure_actions[failure_type]

        if action != expected_action:
            return {
                "allowed": False,
                "decision": "BLOCK",
                "reason": "Recovery action does not match failure type"
            }

        # Apply recovery decisions.
        if action == "CHECK_OPERATION_STATUS":
            return {
                "allowed": True,
                "decision": "CHECK_STATUS",
                "reason": "Check whether the operation already completed"
            }

        elif action == "RETRY_WITH_BACKOFF":
            return {
                "allowed": True,
                "decision": "RETRY",
                "reason": "Temporary service failure"
            }

        elif action == "RETRY_IF_SAFE":
            return {
                "allowed": True,
                "decision": "RETRY_IF_SAFE",
                "reason": "Retry only after checking operation state"
            }

        elif action == "STOP_AND_REQUEST_AUTH":
            return {
                "allowed": False,
                "decision": "STOP",
                "reason": "Authentication is required"
            }

        elif action == "CORRECT_INPUT":
            return {
                "allowed": False,
                "decision": "STOP",
                "reason": "Input correction is required"
            }

        else:
            return {
                "allowed": False,
                "decision": "HUMAN_INTERVENTION",
                "reason": "Human intervention is required"
            }