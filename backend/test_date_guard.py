from sentinel.date_guard import DateGuard

guard = DateGuard()

start = "2026-12-20"
end = "2026-12-30"


# TEST 1: Valid date
print("\n========== TEST 1 ==========")

result1 = guard.check_date(
    requested_date="2026-12-22",
    start_date=start,
    end_date=end
)

print(result1)


# TEST 2: Another valid date
print("\n========== TEST 2 ==========")

result2 = guard.check_date(
    requested_date="2026-12-28",
    start_date=start,
    end_date=end
)

print(result2)


# TEST 3: Invalid date
print("\n========== TEST 3 ==========")

result3 = guard.check_date(
    requested_date="2027-01-05",
    start_date=start,
    end_date=end
)

print(result3)