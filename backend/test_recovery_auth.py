from phoenix.recovery import RecoveryEngine

# Create recovery engine
engine = RecoveryEngine()

booking_data = {
    "hall": "Hall B",
    "date": "2027-02-15",
    "amount": 50000
}

# Simulate authentication failure
print("\n========== AUTHENTICATION FAILURE TEST ==========")

result = engine.recover_booking(
    operation_id="BOOK-4001",
    booking_data=booking_data,
    error="401 Unauthorized"
)

# Display result
print("\n========== FINAL RESULT ==========")

print(result)