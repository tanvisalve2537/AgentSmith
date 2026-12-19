from phoenix.recovery import RecoveryEngine

engine = RecoveryEngine()

operation_id = "BOOK-AUTH-001"

booking_data = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "amount": 45000
}

result = engine.recover_booking(
    operation_id,
    booking_data,
    "500 Internal Server Error"
)

print("\nFINAL RESULT:")
print(result)

print("\nRECOVERY HISTORY:")
print(engine.history.get_summary(operation_id))