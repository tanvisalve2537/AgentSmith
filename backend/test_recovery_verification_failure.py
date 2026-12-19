from phoenix.recovery import RecoveryEngine

engine = RecoveryEngine()

operation_id = "BOOK-VERIFY-FAIL-001"

# Requested booking
requested_booking = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "amount": 45000
}

# Insert an incorrect existing booking into SQLite
wrong_booking = {
    "booking_id": operation_id,
    "hall": "Hall B",
    "date": "2027-01-20",
    "amount": 45000,
    "status": "confirmed"
}

with engine.booking_engine.store.connect() as connection:
    connection.execute("""
        INSERT INTO bookings
        (booking_id, hall, date, amount, status)
        VALUES (?, ?, ?, ?, ?)
    """, (
        wrong_booking["booking_id"],
        wrong_booking["hall"],
        wrong_booking["date"],
        wrong_booking["amount"],
        wrong_booking["status"]
    ))

print("\nINCORRECT BOOKING INSERTED.")

# Start recovery
result = engine.recover_booking(
    operation_id,
    requested_booking,
    "API timeout"
)

print("\nFINAL RESULT:")
print(result)

print("\nRECOVERY HISTORY:")
print(engine.history.get_summary(operation_id))