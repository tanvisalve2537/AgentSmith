from phoenix.idempotency import IdempotencyManager


manager = IdempotencyManager()

operation_id = "TEST-CONFLICT-001"

# Original booking request
request_data = {
    "booking_data": {
        "hall": "Hall A",
        "date": "2027-01-20",
        "amount": 45000
    },
    "maximum_budget": 50000,
    "start_date": "2027-01-01",
    "end_date": "2027-01-31"
}

print("\n========== TEST 1: NEW REQUEST ==========")

result1 = manager.check_operation(
    operation_id,
    request_data
)

print(result1)

# Save the original request
if result1["status"] == "new":

    key = manager.generate_key(
        "BOOK_HALL",
        {
            "operation_id": operation_id,
            **request_data
        }
    )

    manager.save_result(
        key=key,
        result={
            "status": "success",
            "booking": {
                "booking_id": "TEST-BOOK-001"
            }
        },
        operation_id=operation_id,
        request_hash=result1["request_hash"]
    )


print("\n========== TEST 2: IDENTICAL REQUEST ==========")

result2 = manager.check_operation(
    operation_id,
    request_data
)

print(result2)


print("\n========== TEST 3: MODIFIED REQUEST ==========")

modified_request = {
    "booking_data": {
        "hall": "Hall B",
        "date": "2027-01-20",
        "amount": 45000
    },
    "maximum_budget": 50000,
    "start_date": "2027-01-01",
    "end_date": "2027-01-31"
}

result3 = manager.check_operation(
    operation_id,
    modified_request
)

print(result3)