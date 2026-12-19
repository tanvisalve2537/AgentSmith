

from titan.failure_detector import FailureDetector
from titan.checkpoint import CheckpointStore
from titan.retry_controller import RetryController
from titan.idempotency_store import IdempotencyStore


class RecoveryController:

    def __init__(
        self,
        checkpoint_store=None,
        failure_detector=None,
        retry_controller=None,
        idempotency_store=None
    ):
        self.checkpoint_store = (
            checkpoint_store or CheckpointStore()
        )

        self.failure_detector = (
            failure_detector or FailureDetector()
        )

        self.retry_controller = (
            retry_controller or RetryController()
        )

        self.idempotency_store = (
            idempotency_store or IdempotencyStore()
        )

    def recover(
        self,
        execution_id,
        error,
        attempt=1,
        operation_id=None
    ):

        # 1. Classify the failure
        failure_type = self.failure_detector.classify_failure(error)

        # 2. Check whether failure is recoverable
        if not self.failure_detector.is_recoverable(failure_type):
            return {
                "status": "FAILED",
                "reason": "Failure is not recoverable",
                "failure_type": failure_type.value
            }

        # 3. Check retry limit
        if not self.retry_controller.should_retry(
            failure_type, attempt
        ):
            return {
                "status": "FAILED",
                "reason": "Maximum retries reached",
                "failure_type": failure_type.value
            }

        # 4. Check idempotency before retrying
        if operation_id is not None:

            operation = self.idempotency_store.get_operation(
                operation_id
            )

            if operation is None:
                return {
                    "status": "FAILED",
                    "reason": "Operation not found"
                }

            status = operation["status"]

            if status == "SUCCEEDED":
                return {
                    "status": "ALREADY_SUCCEEDED",
                    "reason": "Operation already succeeded"
                }

            if status == "IN_PROGRESS":
                return {
                    "status": "VERIFICATION_REQUIRED",
                    "reason": "Operation is still in progress"
                }

            if status == "UNKNOWN":
                return {
                    "status": "VERIFICATION_REQUIRED",
                    "reason": "Operation outcome is unknown"
                }

            if status != "FAILED":
                return {
                    "status": "FAILED",
                    "reason": "Invalid operation status"
                }

        # 5. Load checkpoint
        checkpoint = self.checkpoint_store.load_checkpoint(
            execution_id
        )

        if checkpoint is None:
            return {
                "status": "FAILED",
                "reason": "No checkpoint available"
            }

        # 6. Prepare failed operation for retry
        if operation_id is not None:
            prepared = self.idempotency_store.prepare_retry(
                operation_id
            )

            if not prepared:
                return {
                    "status": "VERIFICATION_REQUIRED",
                    "reason": "Operation could not be safely prepared for retry"
                }

        # 7. Recovery is ready
        return {
            "status": "RECOVERY_READY",
            "execution_id": execution_id,
            "failure_type": failure_type.value,
            "attempt": attempt,
            "checkpoint": checkpoint
        }
