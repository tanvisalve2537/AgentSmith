from phoenix.recovery_history import RecoveryHistoryManager

history = RecoveryHistoryManager()

operation_id = "TEST-ATTEMPT-COUNT-001"

history.record_event(
    operation_id, 1, "RECOVERY_STARTED", "RUNNING"
)

history.record_event(
    operation_id, 1, "RETRY_STARTED", "RUNNING"
)

history.record_event(
    operation_id, 2, "RETRY_STARTED", "RUNNING"
)

history.record_event(
    operation_id, 3, "RETRY_STARTED", "RUNNING"
)

print("\nRECOVERY SUMMARY:")
print(history.get_summary(operation_id))