from datetime import datetime, timezone

from phoenix.sqlite_store import SQLiteStore


class IntentLogger:

    def __init__(self):

        self.store = SQLiteStore()

    def record(self, operation, status, details=None):

        log_entry = {
            "operation": operation,
            "status": status,
            "details": details or {},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        self.store.save_intent_log(
            operation=operation,
            status=status,
            details=details or {},
            timestamp=log_entry["timestamp"]
        )

        print(f"INTENT LOG: {operation} -> {status}")

        return log_entry

    def get_logs(self):

        return self.store.get_intent_logs()

    def get_latest_status(self, operation):

        logs = self.get_logs()

        for log in reversed(logs):

            if log["operation"] == operation:
                return log["status"]

        return "NOT_FOUND"