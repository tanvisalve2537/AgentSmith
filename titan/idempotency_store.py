

import json
import os
import tempfile
from pathlib import Path
from enum import Enum


class OperationStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class IdempotencyStore:

    def __init__(self, file_path=None):
        if file_path is None:
            file_path = Path("data/idempotency.json")

        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        self.operations = self._load_operations()

    def _load_operations(self):

        if not self.file_path.exists():
            return {}

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:
                operations = json.load(file)

        except json.JSONDecodeError as error:
            raise RuntimeError(
                "Idempotency data is corrupted. "
                "Refusing to start with an empty operation store."
            ) from error

        if not isinstance(operations, dict):
            raise RuntimeError(
                "Invalid idempotency data format. "
                "Expected a JSON object."
            )

        valid_statuses = {
            status.value for status in OperationStatus
        }

        for operation_id, operation in operations.items():

            if not isinstance(operation_id, str):
                raise RuntimeError(
                    "Invalid operation ID in idempotency data."
                )

            if not isinstance(operation, dict):
                raise RuntimeError(
                    f"Invalid record for operation {operation_id}."
                )

            if operation.get("status") not in valid_statuses:
                raise RuntimeError(
                    f"Invalid status for operation {operation_id}."
                )

            if not isinstance(operation.get("details"), dict):
                raise RuntimeError(
                    f"Invalid details for operation {operation_id}."
                )

        return operations

    def _save_operations(self):

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.file_path.parent,
                prefix=self.file_path.name + ".",
                suffix=".tmp",
                delete=False
            ) as file:

                temp_path = Path(file.name)

                json.dump(
                    self.operations,
                    file,
                    indent=4
                )

                file.flush()
                os.fsync(file.fileno())

            os.replace(temp_path, self.file_path)

        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()

    def start_operation(self, operation_id, details=None):

        if not operation_id or not isinstance(operation_id, str):
            raise ValueError("A valid operation ID is required.")

        if operation_id in self.operations:
            return False

        self.operations[operation_id] = {
            "status": OperationStatus.IN_PROGRESS.value,
            "details": details or {}
        }

        self._save_operations()
        return True

    def get_operation(self, operation_id):
        return self.operations.get(operation_id)

    def update_status(self, operation_id, status):

        if operation_id not in self.operations:
            raise KeyError("Operation not found.")

        if not isinstance(status, OperationStatus):
            raise ValueError("Invalid operation status.")

        self.operations[operation_id]["status"] = status.value
        self._save_operations()

    def can_execute(self, operation_id):

        operation = self.get_operation(operation_id)

        if operation is None:
            return True

        return operation["status"] == OperationStatus.FAILED.value

    def prepare_retry(self, operation_id):

        operation = self.get_operation(operation_id)

        if operation is None:
            raise KeyError("Operation not found.")

        if operation["status"] != OperationStatus.FAILED.value:
            return False

        operation["status"] = OperationStatus.IN_PROGRESS.value
        self._save_operations()

        return True
