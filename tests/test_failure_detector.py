
import unittest

from titan.failure_detector import FailureDetector, FailureType


class TestFailureDetector(unittest.TestCase):

    def setUp(self):
        self.detector = FailureDetector()

    def test_api_timeout(self):
        result = self.detector.classify_failure(
            TimeoutError("API timed out")
        )
        self.assertEqual(result, FailureType.API_TIMEOUT)

    def test_network_error(self):
        result = self.detector.classify_failure(
            ConnectionError("Network disconnected")
        )
        self.assertEqual(result, FailureType.NETWORK_ERROR)

    def test_invalid_response(self):
        result = self.detector.classify_failure(
            ValueError("Invalid response")
        )
        self.assertEqual(result, FailureType.INVALID_RESPONSE)

    def test_agent_crash(self):
        result = self.detector.classify_failure(
            RuntimeError("Agent crashed")
        )
        self.assertEqual(result, FailureType.AGENT_CRASH)

    def test_unknown_failure(self):
        result = self.detector.classify_failure(
            Exception("Unexpected error")
        )
        self.assertEqual(result, FailureType.UNKNOWN)

    def test_recoverable_failure(self):
        self.assertTrue(
            self.detector.is_recoverable(FailureType.API_TIMEOUT)
        )
        self.assertTrue(
            self.detector.is_recoverable(FailureType.NETWORK_ERROR)
        )

    def test_non_recoverable_failure(self):
        self.assertFalse(
            self.detector.is_recoverable(FailureType.INVALID_RESPONSE)
        )
        self.assertFalse(
            self.detector.is_recoverable(FailureType.AGENT_CRASH)
        )


if __name__ == "__main__":
    unittest.main()
