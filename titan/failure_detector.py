
from enum import Enum


class FailureType(str, Enum):
    API_TIMEOUT = "API_TIMEOUT"
    NETWORK_ERROR = "NETWORK_ERROR"
    INVALID_RESPONSE = "INVALID_RESPONSE"
    AGENT_CRASH = "AGENT_CRASH"
    UNKNOWN = "UNKNOWN"


class FailureDetector:

    def classify_failure(self, error):

        if isinstance(error, TimeoutError):
            return FailureType.API_TIMEOUT

        if isinstance(error, ConnectionError):
            return FailureType.NETWORK_ERROR

        if isinstance(error, (ValueError, TypeError)):
            return FailureType.INVALID_RESPONSE

        if isinstance(error, RuntimeError):
            return FailureType.AGENT_CRASH

        return FailureType.UNKNOWN

    def is_recoverable(self, failure_type):

        recoverable_failures = {
            FailureType.API_TIMEOUT,
            FailureType.NETWORK_ERROR
        }

        return failure_type in recoverable_failures
