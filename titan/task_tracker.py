
import json
from pathlib import Path
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"


class TaskTracker:

    def __init__(self, file_path=None):

        if file_path is None:
            project_folder = Path(__file__).resolve().parent.parent
            file_path = project_folder / "data" / "tasks.json"

        self.file_path = Path(file_path)

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.tasks = self._load_tasks()

    def _load_tasks(self):

        if not self.file_path.exists():
            return {}

        with self.file_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save_tasks(self):

        with self.file_path.open("w", encoding="utf-8") as file:
            json.dump(self.tasks, file, indent=4)

    def create_task(self, name, description="", dependencies=None):

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Task name cannot be empty.")

        if dependencies is None:
            dependencies = []

        if not isinstance(dependencies, list):
            raise ValueError("Dependencies must be a list.")

        task_id = str(uuid4())

        task = {
            "task_id": task_id,
            "name": name,
            "description": description,
            "status": TaskStatus.PENDING.value,
            "dependencies": dependencies,
            "result": None,
            "error": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

        self.tasks[task_id] = task

        self._save_tasks()

        return task

    def get_task(self, task_id):

        return self.tasks.get(task_id)

    def get_all_tasks(self):

        return list(self.tasks.values())

    def update_status(self, task_id, new_status):

        if task_id not in self.tasks:
            raise ValueError("Task not found.")

        try:
            status = TaskStatus(new_status)
        except ValueError:
            raise ValueError("Invalid task status.")

        task = self.tasks[task_id]

        if status == TaskStatus.COMPLETED:
            for dependency_id in task["dependencies"]:
                dependency = self.tasks.get(dependency_id)

                if dependency is None:
                    raise ValueError("Dependency task not found.")

                if dependency["status"] != TaskStatus.COMPLETED.value:
                    raise ValueError(
                        "Cannot complete task before its dependencies."
                    )

        task["status"] = status.value
        task["updated_at"] = datetime.now(timezone.utc).isoformat()

        self._save_tasks()

        return task

    def update_result(self, task_id, result):

        if task_id not in self.tasks:
            raise ValueError("Task not found.")

        self.tasks[task_id]["result"] = result
        self.tasks[task_id]["updated_at"] = datetime.now(timezone.utc).isoformat()

        self._save_tasks()

        return self.tasks[task_id]

    def block_task(self, task_id, reason):

        if task_id not in self.tasks:
            raise ValueError("Task not found.")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Blocking reason cannot be empty.")

        self.tasks[task_id]["status"] = TaskStatus.BLOCKED.value
        self.tasks[task_id]["error"] = reason
        self.tasks[task_id]["updated_at"] = datetime.now(timezone.utc).isoformat()

        self._save_tasks()

        return self.tasks[task_id]
