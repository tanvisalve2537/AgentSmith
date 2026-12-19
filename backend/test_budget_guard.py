from sentinel.budget_guard import BudgetGuard

guard = BudgetGuard()

# Test 1: Within budget
print("\n========== TEST 1 ==========")

result1 = guard.check_budget(
    amount=45000,
    maximum_budget=50000
)

print(result1)


# Test 2: Exceeds budget
print("\n========== TEST 2 ==========")

result2 = guard.check_budget(
    amount=75000,
    maximum_budget=50000
)

print(result2)