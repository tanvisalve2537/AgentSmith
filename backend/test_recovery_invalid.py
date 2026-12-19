from phoenix.recovery import RecoveryEngine

engine = RecoveryEngine()

booking_data = {
    "hall": "Hall C",
    "date": "INVALID_DATE",
    "amount": 45000
}

print("\n========== INVALID INPUT TEST ==========")

result = engine.recover_booking(
    operation_id="BOOK-5001",
    booking_data=booking_data,
    error="400 Invalid date"
)

print("\n========== FINAL RESULT ==========")

print(result)