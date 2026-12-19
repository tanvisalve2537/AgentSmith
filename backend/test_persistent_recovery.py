from phoenix.recovery import RecoveryEngine

engine = RecoveryEngine()

operation_id = "BOOK-PERSIST-004"

booking_data = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "amount": 45000
}

# Simulate timeout after booking creation
engine.booking_engine.simulate_timeout_after_create = True

try:
    engine.booking_engine.execute_booking(
        operation_id,
        booking_data
    )

except TimeoutError as error:

    print("\nORIGINAL EXECUTION TIMED OUT")

    result = engine.recover_booking(
        operation_id,
        booking_data,
        str(error)
    )

    print("\nFINAL RESULT:")
    print(result)

print("\nRECOVERY HISTORY:")
print(engine.history.get_summary(operation_id))
