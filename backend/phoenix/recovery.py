import time

from phoenix.failure_classifier import FailureClassifier
from phoenix.intent_log import IntentLogger
from phoenix.read_before_write import ReadBeforeWrite
from phoenix.recovery_history import RecoveryHistoryManager
from phoenix.recovery_verifier import RecoveryVerifier
from phoenix.recovery_policy import RecoveryPolicy


class RecoveryEngine:

    def __init__(self):

        self.classifier = FailureClassifier()
        self.policy = RecoveryPolicy()
        self.logger = IntentLogger()
        self.booking_engine = ReadBeforeWrite()
        self.history = RecoveryHistoryManager()
        self.verifier = RecoveryVerifier()

    def verify_recovered_booking(
        self,
        operation_id,
        booking_data,
        booking
    ):

        requested_booking = {
            "booking_id": operation_id,
            **booking_data
        }

        verification = self.verifier.verify_booking(
            requested_booking,
            booking
        )

        if verification["verified"]:

            self.history.record_event(
                operation_id,
                1,
                "RECOVERY_VERIFIED",
                "SUCCESS",
                verification
            )

            return {
                "status": "recovered",
                "verified": True,
                "booking": booking,
                "verification": verification
            }

        self.history.record_event(
            operation_id,
            1,
            "RECOVERY_VERIFICATION_FAILED",
            "FAILED",
            verification
        )

        self.logger.record(
            operation_id,
            "UNVERIFIED",
            verification
        )

        return {
            "status": "unverified",
            "verified": False,
            "reason": verification["reason"],
            "verification": verification
        }

    def recover_booking(self, operation_id, booking_data, error):

        print("\n========== PHOENIX RECOVERY ==========")

        # Step 1: Record recovery start

        self.history.record_event(
            operation_id, 1, "RECOVERY_STARTED", "RUNNING"
        )

        # Step 2: Classify failure

        failure = self.classifier.classify(error)

        print("FAILURE:", failure["type"])

        self.history.record_event(
            operation_id,
            1,
            "FAILURE_DETECTED",
            "FAILED",
            {"error": error, "failure_type": failure["type"]}
        )

        # Step 3: Evaluate recovery policy

        decision = self.policy.evaluate(failure)

        print("POLICY DECISION:", decision["decision"])

        self.history.record_event(
            operation_id,
            1,
            "POLICY_EVALUATED",
            "APPROVED" if decision["allowed"] else "BLOCKED",
            decision
        )

        # Step 4: Record uncertainty

        self.logger.record(
            operation_id,
            "UNKNOWN",
            {"error": error}
        )

        # Step 5: Check existing booking when policy permits

        if decision["decision"] in [
            "CHECK_STATUS",
            "RETRY",
            "RETRY_IF_SAFE"
        ]:

            print("\nCHECKING EXISTING BOOKING...")

            existing = self.booking_engine.check_existing(
                operation_id
            )

            if existing:

                print("EXISTING BOOKING FOUND!")

                verification_result = self.verify_recovered_booking(
                    operation_id,
                    booking_data,
                    existing
                )

                if verification_result["verified"]:

                    self.logger.record(
                        operation_id,
                        "SUCCESS",
                        existing
                    )

                return verification_result

        # Step 6: Stop if policy blocks recovery

        if not decision["allowed"]:

            print("\nRECOVERY BLOCKED BY POLICY")

            return {
                "status": "human_intervention_required",
                "failure": failure,
                "policy_decision": decision
            }

        # Step 7: Retry with backoff

        for attempt in range(3):

            attempt_number = attempt + 1

            self.history.record_event(
                operation_id,
                attempt_number,
                "RETRY_STARTED",
                "RUNNING"
            )

            wait_time = 2 ** attempt

            print(f"\nRETRY ATTEMPT {attempt_number}")
            print(f"Waiting {wait_time} seconds...")

            time.sleep(wait_time)

            try:

                result = self.booking_engine.execute_booking(
                    operation_id,
                    booking_data
                )

            except Exception as retry_error:

                self.history.record_event(
                    operation_id,
                    attempt_number,
                    "RETRY_EXCEPTION",
                    "FAILED",
                    {"error": str(retry_error)}
                )

                existing = self.booking_engine.check_existing(
                    operation_id
                )

                if existing:

                    return self.verify_recovered_booking(
                        operation_id,
                        booking_data,
                        existing
                    )

                continue

            if result["status"] in ["success", "already_exists"]:

                return self.verify_recovered_booking(
                    operation_id,
                    booking_data,
                    result["booking"]
                )

            self.history.record_event(
                operation_id,
                attempt_number,
                "RETRY_FAILED",
                "FAILED",
                result
            )

        # Step 8: Recovery failed

        self.logger.record(
            operation_id,
            "FAILED",
            {"reason": "Maximum retries exceeded"}
        )

        self.history.record_event(
            operation_id,
            3,
            "RECOVERY_FAILED",
            "FAILED",
            {"reason": "Maximum retries exceeded"}
        )

        return {
            "status": "recovery_failed"
        }