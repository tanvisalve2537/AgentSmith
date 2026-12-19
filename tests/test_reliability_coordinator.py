


import unittest
import tempfile
from pathlib import Path

from titan.reliability_coordinator import ReliabilityCoordinator
from titan.idempotency_store import OperationStatus

from titan.memory_store import MemoryStore
from titan.task_tracker import TaskTracker
from titan.checkpoint import CheckpointStore
from titan.goal_manager import GoalManager
from titan.failure_detector import FailureDetector
from titan.retry_controller import RetryController
from titan.idempotency_store import IdempotencyStore


class TestReliabilityCoordinator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temp_dir.name)

        self.coordinator = self.create_coordinator()

    def create_coordinator(self):
        return ReliabilityCoordinator(
            memory_store=MemoryStore(
                self.data_dir / "memory.json"
            ),
            task_tracker=TaskTracker(
                self.data_dir / "tasks.json"
            ),
            checkpoint_store=CheckpointStore(
                self.data_dir / "checkpoints.json"
            ),
            goal_manager=GoalManager(
                self.data_dir / "goals.json"
            ),
            failure_detector=FailureDetector(),
            retry_controller=RetryController(),
            idempotency_store=IdempotencyStore(
                self.data_dir / "idempotency.json"
            )
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_get_memory(self):
        self.coordinator.save_execution_memory(
            "Book a conference hall",
            {"hall": "Hall A"}
        )

        result = self.coordinator.get_execution_memory()

        self.assertIsNotNone(result)

    def test_create_and_get_task(self):
        task = self.coordinator.create_task(
            "Book conference hall",
            "Book Hall A for the event"
        )

        task_id = task["task_id"]

        result = self.coordinator.get_task(task_id)

        self.assertIsNotNone(result)
        self.assertEqual(
            result["name"],
            "Book conference hall"
        )

    def test_save_and_load_checkpoint(self):
        self.coordinator.save_execution_checkpoint(
            "EXEC-001",
            {"step": "booking", "progress": 50}
        )

        result = self.coordinator.load_execution_checkpoint(
            "EXEC-001"
        )

        self.assertEqual(
            result["state"]["step"],
            "booking"
        )

    def test_create_and_get_goal(self):
        goal = self.coordinator.create_execution_goal(
            "Book a conference hall",
            {"hall": "Hall A"}
        )

        goal_id = goal["goal_id"]

        result = self.coordinator.get_execution_goal(goal_id)

        self.assertIsNotNone(result)
        self.assertEqual(
            result["original_instruction"],
            "Book a conference hall"
        )

    def test_duplicate_operation_prevention(self):
        first = self.coordinator.start_operation("OP-001")
        second = self.coordinator.start_operation("OP-001")

        self.assertTrue(first)
        self.assertFalse(second)

    def test_update_operation_status(self):
        self.coordinator.start_operation("OP-002")

        self.coordinator.update_operation_status(
            "OP-002",
            OperationStatus.SUCCEEDED
        )

        self.assertFalse(
            self.coordinator.can_execute_operation("OP-002")
        )

    def test_recover_execution(self):
        self.coordinator.save_execution_checkpoint(
            "EXEC-002",
            {"step": "booking", "progress": 50}
        )

        result = self.coordinator.recover_execution(
            "EXEC-002",
            TimeoutError("API timeout")
        )

        self.assertEqual(
            result["status"],
            "RECOVERY_READY"
        )

    # CRASH AND RESTART TEST

    def test_execution_state_survives_restart(self):

        # First application instance
        first_coordinator = self.coordinator

        first_coordinator.save_execution_memory(
            "Book a conference hall",
            {"hall": "Hall A", "date": "2027-01-15"}
        )

        task = first_coordinator.create_task(
            "Book conference hall",
            "Book Hall A for the event"
        )

        task_id = task["task_id"]

        first_coordinator.save_execution_checkpoint(
            "EXEC-RESTART-001",
            {
                "step": "booking",
                "progress": 60,
                "task_id": task_id
            }
        )

        # Simulate application restart:
        # Create a completely new coordinator using the same files.
        second_coordinator = self.create_coordinator()

        # Verify memory survived
        memory = second_coordinator.get_execution_memory()

        self.assertIsNotNone(memory)
        self.assertEqual(
            memory["original_instruction"],
            "Book a conference hall"
        )

        # Verify task survived
        restored_task = second_coordinator.get_task(task_id)

        self.assertIsNotNone(restored_task)
        self.assertEqual(
            restored_task["name"],
            "Book conference hall"
        )

        # Verify checkpoint survived
        checkpoint = second_coordinator.load_execution_checkpoint(
            "EXEC-RESTART-001"
        )

        self.assertIsNotNone(checkpoint)
        self.assertEqual(
            checkpoint["state"]["step"],
            "booking"
        )
        self.assertEqual(
            checkpoint["state"]["progress"],
            60
        )

        self.assertEqual(
            checkpoint["state"]["task_id"],
            task_id
        )


if __name__ == "__main__":
    unittest.main()
