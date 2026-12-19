from phoenix.recovery import RecoveryEngine

# Create recovery engine
engine = RecoveryEngine()

booking_data = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "amount": 45000
}

# STEP 1: Create a booking first
print("\n========== FIRST BOOKING ==========")

engine.booking_engine.execute_booking(
    operation_id="BOOK-3001",
    booking_data=booking_data
)

# STEP 2: Simulate an API timeout
print("\n========== SIMULATING TIMEOUT ==========")

result = engine.recover_booking(
    operation_id="BOOK-3001",
    booking_data=booking_data,
    error="API timeout"
)

# STEP 3: Display final result
print("\n========== FINAL RESULT ==========")

print(result)