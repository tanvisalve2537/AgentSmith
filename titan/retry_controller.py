
from titan.failure_detector import FailureType


class RetryController:

    def __init__(self, max_retries=3, base_delay=1, max_delay=30):

        if not isinstance(max_retries, int) or isinstance(max_retries, bool) or max_retries < 0:
            raise ValueError("Max retries must be a non-negative integer.")

        if base_delay <= 0:
            raise ValueError("Base delay must be positive.")

        if max_delay <= 0:
            raise ValueError("Max delay must be positive.")

        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

    def should_retry(self, failure_type, attempt):

        if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
            raise ValueError("Attempt must be a positive integer.")

        if attempt > self.max_retries:
            return False

        recoverable_failures = {
            FailureType.API_TIMEOUT,
            FailureType.NETWORK_ERROR
        }

        return failure_type in recoverable_failures

    def get_retry_delay(self, attempt):

        if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
            raise ValueError("Attempt must be a positive integer.")

        delay = self.base_delay * (2 ** (attempt - 1))

        return min(delay, self.max_delay)
