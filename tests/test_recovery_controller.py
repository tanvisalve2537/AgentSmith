


import unittest
import tempfile
from pathlib import Path

from titan.recovery_controller import RecoveryController
from titan.checkpoint import CheckpointStore
from titan.idempotency_store import IdempotencyStore, OperationStatus


class TestRecoveryController(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        checkpoint_path = Path(self.temp_dir.name) / "checkpoints.json"
        idempotency_path = Path(self.temp_dir.name) / "idempotency.json"

        self.checkpoint_store = CheckpointStore(checkpoint_path)
        self.idempotency_store = IdempotencyStore(idempotency_path)

        self.controller = RecoveryController(
            checkpoint_store=self.checkpoint_store,
            idempotency_store=self.idempotency_store
        )

        self.checkpoint_store.save_checkpoint(
            "EXEC-001",
            {"step": "booking", "progress": 50}
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_successful_recovery(self):
        result = self.controller.recover(
            "EXEC-001",
            TimeoutError("API timeout")
        )

        self.assertEqual(result["status"], "RECOVERY_READY")
        self.assertEqual(
            result["checkpoint"]["state"]["step"],
            "booking"
        )
        self.assertEqual(
            result["checkpoint"]["state"]["progress"],
            50
        )

    def test_non_recoverable_failure(self):
        result = self.controller.recover(
            "EXEC-001",
            ValueError("Invalid response")
        )

        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(
            result["reason"],
            "Failure is not recoverable"
        )

    def test_maximum_retries_reached(self):
        result = self.controller.recover(
            "EXEC-001",
            TimeoutError("API timeout"),
            attempt=4
        )

        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(
            result["reason"],
            "Maximum retries reached"
        )

    def test_missing_checkpoint(self):
        result = self.controller.recover(
            "EXEC-999",
            TimeoutError("API timeout")
        )

        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(
            result["reason"],
            "No checkpoint available"
        )

    def test_network_error_recovery(self):
        result = self.controller.recover(
            "EXEC-001",
            ConnectionError("Network disconnected")
        )

        self.assertEqual(result["status"], "RECOVERY_READY")
        self.assertEqual(
            result["failure_type"],
            "NETWORK_ERROR"
        )

    def test_succeeded_operation_not_retried(self):
        self.idempotency_store.start_operation("OP-001")
        self.idempotency_store.update_status(
            "OP-001",
            OperationStatus.SUCCEEDED
        )

        result = self.controller.recover(
            "EXEC-001",
            TimeoutError("API timeout"),
            operation_id="OP-001"
        )

        self.assertEqual(result["status"], "ALREADY_SUCCEEDED")

    def test_in_progress_operation_requires_verification(self):
        self.idempotency_store.start_operation("OP-002")

        result = self.controller.recover(
            "EXEC-001",
            TimeoutError("API timeout"),
            operation_id="OP-002"
        )

        self.assertEqual(
            result["status"],
            "VERIFICATION_REQUIRED"
        )

    def test_unknown_operation_requires_verification(self):
        self.idempotency_store.start_operation("OP-003")
        self.idempotency_store.update_status(
            "OP-003",
            OperationStatus.UNKNOWN
        )

        result = self.controller.recover(
            "EXEC-001",
            TimeoutError("API timeout"),
            operation_id="OP-003"
        )

        self.assertEqual(
            result["status"],
            "VERIFICATION_REQUIRED"
        )

    def test_failed_operation_can_be_prepared_for_retry(self):
        self.idempotency_store.start_operation("OP-004")
        self.idempotency_store.update_status(
            "OP-004",
            OperationStatus.FAILED
        )

        result = self.controller.recover(
            "EXEC-001",
            TimeoutError("API timeout"),
            operation_id="OP-004"
        )

        self.assertEqual(result["status"], "RECOVERY_READY")

        operation = self.idempotency_store.get_operation("OP-004")

        self.assertEqual(
            operation["status"],
            OperationStatus.IN_PROGRESS.value
        )

    def test_missing_operation_blocks_recovery(self):
        result = self.controller.recover(
            "EXEC-001",
            TimeoutError("API timeout"),
            operation_id="OP-999"
        )

        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["reason"], "Operation not found")

    def test_failed_operation_without_checkpoint_is_not_prepared(self):
        self.idempotency_store.start_operation("OP-005")
        self.idempotency_store.update_status(
            "OP-005",
            OperationStatus.FAILED
        )

        result = self.controller.recover(
            "EXEC-999",
            TimeoutError("API timeout"),
            operation_id="OP-005"
        )

        self.assertEqual(result["status"], "FAILED")

        operation = self.idempotency_store.get_operation("OP-005")

        self.assertEqual(
            operation["status"],
            OperationStatus.FAILED.value
        )


if __name__ == "__main__":
    unittest.main()
