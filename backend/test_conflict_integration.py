from execution_coordinator import ExecutionCoordinator
import uuid


# Create coordinator
coordinator = ExecutionCoordinator()

# Generate a fresh operation ID for every test run
operation_id = "BOOK-INT-" + str(uuid.uuid4())[:8].upper()

maximum_budget = 50000
start_date = "2027-01-01"
end_date = "2027-01-31"


# ORIGINAL BOOKING
booking_data = {
    "hall": "Hall A",
    "date": "2027-01-20",
    "amount": 45000
}


# TEST 1: NEW BOOKING
print("\n========== TEST 1: NEW BOOKING ==========")

result1 = coordinator.execute_booking(
    operation_id=operation_id,
    booking_data=booking_data,
    maximum_budget=maximum_budget,
    start_date=start_date,
    end_date=end_date
)

print("\nRESULT 1:")
print(result1)


# TEST 2: IDENTICAL REQUEST
print("\n========== TEST 2: IDENTICAL REQUEST ==========")

result2 = coordinator.execute_booking(
    operation_id=operation_id,
    booking_data=booking_data,
    maximum_budget=maximum_budget,
    start_date=start_date,
    end_date=end_date
)

print("\nRESULT 2:")
print(result2)


# TEST 3: MODIFIED REQUEST WITH SAME OPERATION ID
print("\n========== TEST 3: MODIFIED REQUEST ==========")

modified_booking = {
    "hall": "Hall B",
    "date": "2027-01-20",
    "amount": 45000
}

result3 = coordinator.execute_booking(
    operation_id=operation_id,
    booking_data=modified_booking,
    maximum_budget=maximum_budget,
    start_date=start_date,
    end_date=end_date
)

print("\nRESULT 3:")
print(result3)