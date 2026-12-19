from phoenix.intent_log import IntentLogger

logger = IntentLogger()

logger.record("BOOK_HALL", "STARTED")

logger.record(
    "BOOK_HALL",
    "UNKNOWN",
    {"reason": "API timeout"}
)

logger.record(
    "BOOK_HALL",
    "SUCCESS",
    {"booking_id": "BOOK-1001"}
)

print("\nALL INTENT LOGS:")

for log in logger.get_logs():
    print(log)

print("\nLATEST STATUS:")

print(logger.get_latest_status("BOOK_HALL"))