import hashlib
import json

from phoenix.sqlite_store import SQLiteStore


class IdempotencyManager:

    def __init__(self):
        self.store = SQLiteStore()

    def generate_key(self, operation, data):

        content = {
            "operation": operation,
            "data": data
        }

        serialized = json.dumps(content, sort_keys=True)

        return hashlib.sha256(
            serialized.encode()
        ).hexdigest()

    def generate_request_hash(self, data):

        serialized = json.dumps(
            data,
            sort_keys=True
        )

        return hashlib.sha256(
            serialized.encode()
        ).hexdigest()

    def check_operation(self, operation_id, request_data):

        request_hash = self.generate_request_hash(
            request_data
        )

        existing = self.store.get_by_operation_id(
            operation_id
        )

        if existing:

            if existing["request_hash"] == request_hash:

                return {
                    "status": "duplicate",
                    "result": existing["result"]
                }

            return {
                "status": "conflict",
                "message": "Same operation ID used with different request data"
            }

        return {
            "status": "new",
            "request_hash": request_hash
        }

    def get_result(self, key):

        return self.store.get_operation(key)

    def save_result(
        self,
        key,
        result,
        operation_id,
        request_hash
    ):

        self.store.save_operation(
            key=key,
            operation="BOOK_HALL",
            status=result.get("status", "SUCCESS"),
            result=result,
            operation_id=operation_id,
            request_hash=request_hash
        )