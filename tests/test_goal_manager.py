
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from titan.goal_manager import GoalManager


class TestGoalManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.file_path = Path(self.temp_dir.name) / "goals.json"
        self.manager = GoalManager(self.file_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    # Test 1: Create a new goal
    def test_create_goal(self):

        goal = self.manager.create_goal(
            "Organise a conference",
            {"budget": 50000, "date": "20 January"}
        )

        self.assertEqual(
            goal["original_instruction"],
            "Organise a conference"
        )

        self.assertEqual(goal["version"], 1)
        self.assertEqual(goal["constraints"]["budget"], 50000)

    # Test 2: Retrieve an existing goal
    def test_get_goal(self):

        goal = self.manager.create_goal(
            "Book a conference hall",
            {"budget": 50000}
        )

        retrieved = self.manager.get_goal(goal["goal_id"])

        self.assertEqual(
            retrieved["current_instruction"],
            "Book a conference hall"
        )

    # Test 3: Update an existing goal
    def test_update_goal(self):

        goal = self.manager.create_goal(
            "Organise a conference",
            {"budget": 50000}
        )

        result = self.manager.update_goal(
            goal["goal_id"],
            "Organise a conference on 25 January",
            {"budget": 60000}
        )

        self.assertTrue(result["changed"])
        self.assertEqual(result["version"], 2)

    # Test 4: Detect constraint changes
    def test_compare_constraints(self):

        changes = self.manager.compare_constraints(
            {"budget": 50000, "date": "20 January"},
            {"budget": 60000, "date": "25 January"}
        )

        self.assertEqual(len(changes), 2)

    # Test 5: Maintain goal history
    def test_goal_history(self):

        goal = self.manager.create_goal(
            "Organise a conference",
            {"budget": 50000}
        )

        self.manager.update_goal(
            goal["goal_id"],
            "Organise a conference on 25 January",
            {"budget": 60000}
        )

        history = self.manager.get_goal_history(goal["goal_id"])

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["version"], 1)
        self.assertEqual(history[1]["version"], 2)

    # Test 6: Handle missing goal
    def test_missing_goal(self):

        with self.assertRaises(ValueError):
            self.manager.update_goal(
                "invalid_id",
                "Updated conference"
            )

    # Test 7: Reject empty instructions
    def test_empty_instruction(self):

        with self.assertRaises(ValueError):
            self.manager.create_goal("")

    # Test 8: Persistence after reopening
    def test_goal_persistence(self):

        goal = self.manager.create_goal(
            "Organise a conference",
            {"budget": 50000}
        )

        reopened_manager = GoalManager(self.file_path)

        retrieved = reopened_manager.get_goal(goal["goal_id"])

        self.assertIsNotNone(retrieved)
        self.assertEqual(
            retrieved["original_instruction"],
            "Organise a conference"
        )


if __name__ == "__main__":
    unittest.main()
