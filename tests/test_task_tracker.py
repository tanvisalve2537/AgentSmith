import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from titan.task_tracker import TaskTracker, TaskStatus


class TestTaskTracker(unittest.TestCase):

    def test_create_task(self):

        with TemporaryDirectory() as temp:

            tracker = TaskTracker(Path(temp) / "tasks.json")

            task = tracker.create_task(
                "Find conference hall",
                "Find a hall for 100 people"
            )

            self.assertEqual(task["name"], "Find conference hall")
            self.assertEqual(task["status"], "PENDING")

    def test_update_status(self):

        with TemporaryDirectory() as temp:

            tracker = TaskTracker(Path(temp) / "tasks.json")

            task = tracker.create_task("Find venue")

            updated = tracker.update_status(
                task["task_id"],
                TaskStatus.IN_PROGRESS
            )

            self.assertEqual(updated["status"], "IN_PROGRESS")

    def test_block_task(self):

        with TemporaryDirectory() as temp:

            tracker = TaskTracker(Path(temp) / "tasks.json")

            task = tracker.create_task("Book conference hall")

            blocked = tracker.block_task(
                task["task_id"],
                "Booking API unavailable"
            )

            self.assertEqual(blocked["status"], "BLOCKED")
            self.assertEqual(
                blocked["error"],
                "Booking API unavailable"
            )

    def test_task_persistence(self):

        with TemporaryDirectory() as temp:

            file_path = Path(temp) / "tasks.json"

            tracker1 = TaskTracker(file_path)

            task = tracker1.create_task("Invite speakers")

            # Create a new tracker using the same file
            tracker2 = TaskTracker(file_path)

            retrieved = tracker2.get_task(task["task_id"])

            self.assertIsNotNone(retrieved)
            self.assertEqual(
                retrieved["name"],
                "Invite speakers"
            )

    def test_dependency_check(self):

        with TemporaryDirectory() as temp:

            tracker = TaskTracker(Path(temp) / "tasks.json")

            first_task = tracker.create_task("Check availability")

            second_task = tracker.create_task(
                "Book hall",
                dependencies=[first_task["task_id"]]
            )

            # Cannot complete before dependency
            with self.assertRaises(ValueError):
                tracker.update_status(
                    second_task["task_id"],
                    "COMPLETED"
                )

            # Complete first task
            tracker.update_status(
                first_task["task_id"],
                "COMPLETED"
            )

            # Now second task can complete
            result = tracker.update_status(
                second_task["task_id"],
                "COMPLETED"
            )

            self.assertEqual(result["status"], "COMPLETED")


if __name__ == "__main__":
    unittest.main()
