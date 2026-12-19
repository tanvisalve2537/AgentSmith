import json
from datetime import datetime, timezone

from phoenix.sqlite_store import SQLiteStore


class RecoveryHistoryManager:

    def __init__(self):
        self.store = SQLiteStore()

    # Record a recovery event
    def record_event(
        self,
        operation_id,
        attempt,
        event,
        status,
        details=None
    ):
        timestamp = datetime.now(timezone.utc).isoformat()

        with self.store.connect() as connection:
            connection.execute("""
                INSERT INTO recovery_history
                (
                    operation_id,
                    attempt,
                    event,
                    status,
                    details,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                operation_id,
                attempt,
                event,
                status,
                json.dumps(details or {}),
                timestamp
            ))

        print(f"RECOVERY HISTORY: {operation_id} -> {event}")

    # Retrieve history of one operation
    def get_history(self, operation_id):
        with self.store.connect() as connection:
            cursor = connection.execute("""
                SELECT attempt, event, status, details, timestamp
                FROM recovery_history
                WHERE operation_id = ?
                ORDER BY id ASC
            """, (operation_id,))

            rows = cursor.fetchall()

        history = []

        for row in rows:
            history.append({
                "attempt": row[0],
                "event": row[1],
                "status": row[2],
                "details": json.loads(row[3]) if row[3] else {},
                "timestamp": row[4]
            })

        return history

    # Generate recovery summary
    def get_summary(self, operation_id):
        history = self.get_history(operation_id)

        retry_attempts = sum(
            1 for item in history
            if item["event"] == "RETRY_STARTED"
        )

        return {
            "operation_id": operation_id,
            "total_events": len(history),
            "total_attempts": retry_attempts,
            "history": history
        }