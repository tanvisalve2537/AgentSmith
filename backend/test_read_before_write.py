
from phoenix.read_before_write import ReadBeforeWrite

engine = ReadBeforeWrite()

booking_data = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "amount": 45000
}

print("\n========== FIRST REQUEST ==========")

result1 = engine.execute_booking(
    "BOOK-1001",
    booking_data
)

print(result1)


print("\n========== SECOND REQUEST ==========")

result2 = engine.execute_booking(
    "BOOK-1001",
    booking_data
)

print(result2)
