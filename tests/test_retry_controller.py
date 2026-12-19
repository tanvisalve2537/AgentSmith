
import unittest

from titan.retry_controller import RetryController
from titan.failure_detector import FailureType


class TestRetryController(unittest.TestCase):

    def setUp(self):
        self.controller = RetryController(
            max_retries=3,
            base_delay=1,
            max_delay=10
        )

    def test_retry_api_timeout(self):
        self.assertTrue(
            self.controller.should_retry(
                FailureType.API_TIMEOUT, 1
            )
        )

    def test_retry_network_error(self):
        self.assertTrue(
            self.controller.should_retry(
                FailureType.NETWORK_ERROR, 1
            )
        )

    def test_no_retry_invalid_response(self):
        self.assertFalse(
            self.controller.should_retry(
                FailureType.INVALID_RESPONSE, 1
            )
        )

    def test_max_retries_reached(self):
        self.assertFalse(
            self.controller.should_retry(
                FailureType.API_TIMEOUT, 4
            )
        )

    def test_exponential_backoff(self):
        self.assertEqual(self.controller.get_retry_delay(1), 1)
        self.assertEqual(self.controller.get_retry_delay(2), 2)
        self.assertEqual(self.controller.get_retry_delay(3), 4)

    def test_maximum_delay_limit(self):
        self.assertEqual(self.controller.get_retry_delay(5), 10)

    def test_invalid_attempt(self):
        with self.assertRaises(ValueError):
            self.controller.get_retry_delay(0)


if __name__ == "__main__":
    unittest.main()
