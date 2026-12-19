from phoenix.idempotency import IdempotencyManager

manager = IdempotencyManager()

booking_data = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "budget": 50000
}

# First booking request
print("\nFIRST REQUEST")

result1 = manager.execute_once(
    "BOOK_HALL",
    booking_data
)

print(result1)


# Second booking request
print("\nSECOND REQUEST")

result2 = manager.execute_once(
    "BOOK_HALL",
    booking_data
)

print(result2)