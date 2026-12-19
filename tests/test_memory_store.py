
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from titan.memory_store import MemoryStore


class TestMemoryStore(unittest.TestCase):

    def test_save_and_retrieve_memory(self):

        with TemporaryDirectory() as temp:
            file_path = Path(temp) / "memory.json"

            store = MemoryStore(file_path)

            store.save_memory(
                "Find a laptop under 80000",
                {
                    "budget": 80000,
                    "ram": "16 GB"
                }
            )

            memory = store.get_memory()

            self.assertEqual(
                memory["original_instruction"],
                "Find a laptop under 80000"
            )

            self.assertEqual(
                memory["constraints"]["budget"],
                80000
            )

    def test_reinject_memory(self):

        with TemporaryDirectory() as temp:
            store = MemoryStore(Path(temp) / "memory.json")

            store.save_memory(
                "Find a laptop",
                {"budget": 80000}
            )

            context = store.get_context_for_step("Search")

            self.assertEqual(
                context["current_step"],
                "Search"
            )

            self.assertEqual(
                context["original_instruction"],
                "Find a laptop"
            )
        
    def test_memory_persistence(self):

        with TemporaryDirectory() as temp:

            file_path = Path(temp) / "memory.json"

            # First object saves memory
            store1 = MemoryStore(file_path)

            store1.save_memory(
                "Organise a technical conference",
                {"budget": 50000, "capacity": 100}
            )

            # Create a new object using the same file
            del store1

            store2 = MemoryStore(file_path)

            memory = store2.get_memory()

            self.assertIsNotNone(memory)

            self.assertEqual(
                memory["original_instruction"],
                "Organise a technical conference"
            )

            self.assertEqual(
                memory["constraints"]["budget"],
                50000
            )


    def test_missing_memory(self):

        with TemporaryDirectory() as temp:

            file_path = Path(temp) / "missing_memory.json"

            store = MemoryStore(file_path)

            # Check that missing memory returns None
            self.assertIsNone(store.get_memory())

            # Check that context retrieval raises ValueError
            with self.assertRaises(ValueError):
                store.get_context_for_step("Find venue")



if __name__ == "__main__":
    unittest.main()
