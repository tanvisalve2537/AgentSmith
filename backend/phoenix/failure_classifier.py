
class FailureClassifier:

    def classify(self, error):

        error = str(error).lower()

        if "timeout" in error:
            return {
                "type": "TIMEOUT",
                "action": "CHECK_OPERATION_STATUS"
            }

        elif "401" in error or "unauthorized" in error:
            return {
                "type": "AUTHENTICATION_ERROR",
                "action": "STOP_AND_REQUEST_AUTH"
            }

        elif "400" in error or "invalid" in error:
            return {
                "type": "INVALID_INPUT",
                "action": "CORRECT_INPUT"
            }

        elif "503" in error or "unavailable" in error:
            return {
                "type": "SERVICE_UNAVAILABLE",
                "action": "RETRY_WITH_BACKOFF"
            }

        elif "500" in error or "internal server error" in error:
            return {
                "type": "SERVER_ERROR",
                "action": "RETRY_IF_SAFE"
            }

        else:
            return {
                "type": "UNKNOWN_ERROR",
                "action": "REQUEST_HUMAN_INTERVENTION"
            }
