import sqlite3
import json
from pathlib import Path


class SQLiteStore:

    def __init__(self):

        self.db_path = Path(__file__).resolve().parents[1] / "titan.db"

        self.create_table()

    def connect(self):

        return sqlite3.connect(self.db_path)

    def create_table(self):

        with self.connect() as connection:

            # Operations table
            connection.execute("""
                CREATE TABLE IF NOT EXISTS operations (
                    idempotency_key TEXT PRIMARY KEY,
                    operation TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Persistent intent logs table
            connection.execute("""
                CREATE TABLE IF NOT EXISTS intent_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation TEXT NOT NULL,
                    status TEXT NOT NULL,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
                        # Recovery history table
            connection.execute("""
                CREATE TABLE IF NOT EXISTS recovery_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    operation_id TEXT NOT NULL,
                    attempt INTEGER NOT NULL,
                    event TEXT NOT NULL,
                    status TEXT NOT NULL,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
                        # Persistent bookings table
            connection.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    booking_id TEXT PRIMARY KEY,
                    hall TEXT NOT NULL,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Check existing columns
            cursor = connection.execute(
                "PRAGMA table_info(operations)"
            )

            columns = [row[1] for row in cursor.fetchall()]

            if "operation_id" not in columns:

                connection.execute("""
                    ALTER TABLE operations
                    ADD COLUMN operation_id TEXT
                """)

            if "request_hash" not in columns:

                connection.execute("""
                    ALTER TABLE operations
                    ADD COLUMN request_hash TEXT
                """)

            # Prevent duplicate operation IDs
            connection.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                idx_unique_operation_id
                ON operations(operation_id)
                WHERE operation_id IS NOT NULL
            """)

    def get_operation(self, key):

        with self.connect() as connection:

            cursor = connection.execute(
                "SELECT result FROM operations WHERE idempotency_key = ?",
                (key,)
            )

            row = cursor.fetchone()

            if row:
                return json.loads(row[0])

            return None

    def get_by_operation_id(self, operation_id):

        with self.connect() as connection:

            cursor = connection.execute("""
                SELECT idempotency_key, request_hash, result
                FROM operations
                WHERE operation_id = ?
            """, (operation_id,))

            row = cursor.fetchone()

            if row:

                return {
                    "idempotency_key": row[0],
                    "request_hash": row[1],
                    "result": json.loads(row[2])
                }

            return None

    def save_operation(
        self,
        key,
        operation,
        status,
        result,
        operation_id=None,
        request_hash=None
    ):

        with self.connect() as connection:

            connection.execute("""
                INSERT INTO operations
                (
                    idempotency_key,
                    operation,
                    status,
                    result,
                    operation_id,
                    request_hash
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                key,
                operation,
                status,
                json.dumps(result),
                operation_id,
                request_hash
            ))

    # Save intent log
    def save_intent_log(self, operation, status, details, timestamp):

        with self.connect() as connection:

            connection.execute("""
                INSERT INTO intent_logs
                (operation, status, details, timestamp)
                VALUES (?, ?, ?, ?)
            """, (
                operation,
                status,
                json.dumps(details),
                timestamp
            ))

    # Retrieve intent logs
    def get_intent_logs(self):

        with self.connect() as connection:

            cursor = connection.execute("""
                SELECT operation, status, details, timestamp
                FROM intent_logs
                ORDER BY id ASC
            """)

            rows = cursor.fetchall()

            logs = []

            for row in rows:

                logs.append({
                    "operation": row[0],
                    "status": row[1],
                    "details": json.loads(row[2]) if row[2] else {},
                    "timestamp": row[3]
                })

            return logs