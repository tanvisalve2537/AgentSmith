
import json
from pathlib import Path
from datetime import datetime, timezone


class CheckpointStore:

    def __init__(self, file_path=None):

        if file_path is None:
            project_folder = Path(__file__).resolve().parent.parent
            file_path = project_folder / "data" / "checkpoints.json"

        self.file_path = Path(file_path)

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def _load_all_checkpoints(self):

        if not self.file_path.exists():
            return {}

        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                data = json.load(file)

        except json.JSONDecodeError as error:
            raise ValueError("Checkpoint file is corrupted.") from error

        if not isinstance(data, dict):
            raise ValueError("Invalid checkpoint file format.")

        return data

    def _save_all_checkpoints(self, checkpoints):

        # Write to a temporary file first.
        # This helps protect the previous file if writing fails.
        temp_path = self.file_path.with_suffix(".tmp")

        try:
            with temp_path.open("w", encoding="utf-8") as file:
                json.dump(checkpoints, file, indent=4)

            # Replace the old file after successful writing.
            temp_path.replace(self.file_path)

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def save_checkpoint(self, execution_id, state):

        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError("Execution ID cannot be empty.")

        if not isinstance(state, dict):
            raise ValueError("Execution state must be a dictionary.")

        # Ensure state can be converted to JSON.
        try:
            json.dumps(state)
        except (TypeError, ValueError) as error:
            raise ValueError("Execution state must be JSON serializable.") from error

        checkpoints = self._load_all_checkpoints()

        checkpoint = {
            "execution_id": execution_id,
            "state": state,
            "saved_at": datetime.now(timezone.utc).isoformat()
        }

        checkpoints[execution_id] = checkpoint

        self._save_all_checkpoints(checkpoints)

        return checkpoint

    def load_checkpoint(self, execution_id):

        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError("Execution ID cannot be empty.")

        checkpoints = self._load_all_checkpoints()

        return checkpoints.get(execution_id)

    def has_checkpoint(self, execution_id):

        return self.load_checkpoint(execution_id) is not None

    def delete_checkpoint(self, execution_id):

        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError("Execution ID cannot be empty.")

        checkpoints = self._load_all_checkpoints()

        if execution_id not in checkpoints:
            return False

        del checkpoints[execution_id]

        self._save_all_checkpoints(checkpoints)

        return True
