


import unittest
import tempfile
import json
from pathlib import Path

from titan.idempotency_store import (
    IdempotencyStore,
    OperationStatus
)


class TestIdempotencyStore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.file_path = Path(self.temp_dir.name) / "idempotency.json"
        self.store = IdempotencyStore(self.file_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_start_operation(self):
        result = self.store.start_operation("OP-001")
        self.assertTrue(result)

    def test_prevent_duplicate_operation(self):
        self.store.start_operation("OP-001")
        result = self.store.start_operation("OP-001")
        self.assertFalse(result)

    def test_get_operation(self):
        self.store.start_operation("OP-001")
        operation = self.store.get_operation("OP-001")
        self.assertEqual(operation["status"], "IN_PROGRESS")

    def test_update_status(self):
        self.store.start_operation("OP-001")

        self.store.update_status(
            "OP-001",
            OperationStatus.SUCCEEDED
        )

        operation = self.store.get_operation("OP-001")
        self.assertEqual(operation["status"], "SUCCEEDED")

    def test_unknown_operation_cannot_execute(self):
        self.store.start_operation("OP-001")

        self.store.update_status(
            "OP-001",
            OperationStatus.UNKNOWN
        )

        self.assertFalse(self.store.can_execute("OP-001"))

    def test_failed_operation_can_retry(self):
        self.store.start_operation("OP-001")

        self.store.update_status(
            "OP-001",
            OperationStatus.FAILED
        )

        self.assertTrue(self.store.can_execute("OP-001"))

    def test_persistence(self):
        self.store.start_operation("OP-001")

        new_store = IdempotencyStore(self.file_path)

        self.assertIsNotNone(
            new_store.get_operation("OP-001")
        )

    def test_prepare_retry(self):
        self.store.start_operation("OP-001")

        self.store.update_status(
            "OP-001",
            OperationStatus.FAILED
        )

        result = self.store.prepare_retry("OP-001")

        self.assertTrue(result)

        self.assertEqual(
            self.store.get_operation("OP-001")["status"],
            "IN_PROGRESS"
        )

    # CORRUPTED DATA TESTS

    def test_corrupted_json_raises_error(self):
        self.file_path.write_text(
            '{"OP-001": {"status":',
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            IdempotencyStore(self.file_path)

    def test_corrupted_file_is_not_overwritten(self):
        corrupted_content = '{"OP-001": invalid JSON'

        self.file_path.write_text(
            corrupted_content,
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            IdempotencyStore(self.file_path)

        self.assertEqual(
            self.file_path.read_text(encoding="utf-8"),
            corrupted_content
        )

    def test_json_list_is_rejected(self):
        self.file_path.write_text(
            '["OP-001", "OP-002"]',
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            IdempotencyStore(self.file_path)

    def test_invalid_operation_status_is_rejected(self):
        invalid_data = {
            "OP-001": {
                "status": "INVALID_STATUS",
                "details": {}
            }
        }

        self.file_path.write_text(
            json.dumps(invalid_data),
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            IdempotencyStore(self.file_path)

    def test_invalid_operation_details_are_rejected(self):
        invalid_data = {
            "OP-001": {
                "status": "IN_PROGRESS",
                "details": "not a dictionary"
            }
        }

        self.file_path.write_text(
            json.dumps(invalid_data),
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            IdempotencyStore(self.file_path)


if __name__ == "__main__":
    unittest.main()


