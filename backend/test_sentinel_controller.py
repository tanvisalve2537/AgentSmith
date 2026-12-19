from sentinel.sentinel_controller import SentinelController

sentinel = SentinelController()


# TEST 1: Normal permitted action

print("\n========== TEST 1 ==========")

result1 = sentinel.authorize_action(
    action="READ_INVOICE"
)

print("FINAL RESULT:", result1)


# TEST 2: Blocked action

print("\n========== TEST 2 ==========")

result2 = sentinel.authorize_action(
    action="DELETE_FINANCIAL_RECORDS"
)

print("FINAL RESULT:", result2)


# TEST 3: Payment within budget

print("\n========== TEST 3 ==========")

result3 = sentinel.authorize_action(
    action="MAKE_PAYMENT",
    amount=45000,
    maximum_budget=50000
)

print("FINAL RESULT:", result3)