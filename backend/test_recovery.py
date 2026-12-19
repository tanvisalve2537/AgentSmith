from phoenix.recovery import RecoveryEngine

engine = RecoveryEngine()

booking_data = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "amount": 45000
}

result = engine.recover_booking(
    operation_id="BOOK-2001",
    booking_data=booking_data,
    error="API timeout"
)

print("\n========== FINAL RESULT ==========")

print(result)