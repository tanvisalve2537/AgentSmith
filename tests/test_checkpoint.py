
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from titan.checkpoint import CheckpointStore


class TestCheckpointStore(unittest.TestCase):

    def test_save_checkpoint(self):

        with TemporaryDirectory() as temp:

            store = CheckpointStore(Path(temp) / "checkpoints.json")

            state = {
                "original_instruction": "Organise a conference",
                "current_step": "Book hall",
                "completed_tasks": ["Find hall", "Check budget"]
            }

            checkpoint = store.save_checkpoint("execution_1", state)

            self.assertEqual(checkpoint["execution_id"], "execution_1")
            self.assertEqual(checkpoint["state"], state)

    def test_load_checkpoint(self):

        with TemporaryDirectory() as temp:

            store = CheckpointStore(Path(temp) / "checkpoints.json")

            state = {
                "current_step": "Invite speakers"
            }

            store.save_checkpoint("execution_1", state)

            loaded = store.load_checkpoint("execution_1")

            self.assertEqual(loaded["state"], state)

    def test_checkpoint_persistence(self):

        with TemporaryDirectory() as temp:

            file_path = Path(temp) / "checkpoints.json"

            store1 = CheckpointStore(file_path)

            store1.save_checkpoint(
                "execution_1",
                {"current_step": "Book hall"}
            )

            # Simulate restarting the application
            store2 = CheckpointStore(file_path)

            loaded = store2.load_checkpoint("execution_1")

            self.assertIsNotNone(loaded)
            self.assertEqual(
                loaded["state"]["current_step"],
                "Book hall"
            )

    def test_missing_checkpoint(self):

        with TemporaryDirectory() as temp:

            store = CheckpointStore(Path(temp) / "checkpoints.json")

            self.assertIsNone(
                store.load_checkpoint("missing_execution")
            )

            self.assertFalse(
                store.has_checkpoint("missing_execution")
            )

    def test_multiple_checkpoints(self):

        with TemporaryDirectory() as temp:

            store = CheckpointStore(Path(temp) / "checkpoints.json")

            store.save_checkpoint(
                "execution_1",
                {"current_step": "Find hall"}
            )

            store.save_checkpoint(
                "execution_2",
                {"current_step": "Invite speakers"}
            )

            first = store.load_checkpoint("execution_1")
            second = store.load_checkpoint("execution_2")

            self.assertEqual(
                first["state"]["current_step"],
                "Find hall"
            )

            self.assertEqual(
                second["state"]["current_step"],
                "Invite speakers"
            )

    def test_delete_checkpoint(self):

        with TemporaryDirectory() as temp:

            store = CheckpointStore(Path(temp) / "checkpoints.json")

            store.save_checkpoint(
                "execution_1",
                {"current_step": "Book hall"}
            )

            result = store.delete_checkpoint("execution_1")

            self.assertTrue(result)

            self.assertIsNone(
                store.load_checkpoint("execution_1")
            )

            # Deleting a missing checkpoint should return False
            self.assertFalse(
                store.delete_checkpoint("execution_1")
            )


if __name__ == "__main__":
    unittest.main()
