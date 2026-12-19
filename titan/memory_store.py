
import json
from pathlib import Path
from datetime import datetime, timezone


class MemoryStore:

    def __init__(self, file_path=None):

        if file_path is None:
            project_folder = Path(__file__).resolve().parent.parent
            file_path = project_folder / "data" / "memory.json"

        self.file_path = Path(file_path)

        # Create the data folder if it does not exist
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def save_memory(self, original_instruction, constraints):

        memory = {
            "original_instruction": original_instruction,
            "constraints": constraints,
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        # Save memory in JSON format
        with self.file_path.open("w", encoding="utf-8") as file:
            json.dump(memory, file, indent=4)

        return memory

    def get_memory(self):

        # Check whether memory exists
        if not self.file_path.exists():
            return None

        # Read saved memory
        with self.file_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def get_context_for_step(self, step_name):

        memory = self.get_memory()

        if memory is None:
            raise ValueError("No memory found. Save instructions first.")

        # Re-inject original instructions at every step
        context = {
            "current_step": step_name,
            "original_instruction": memory["original_instruction"],
            "constraints": memory["constraints"]
        }

        return context
