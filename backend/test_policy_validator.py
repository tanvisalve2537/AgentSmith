from sentinel.policy_validator import PolicyValidator

validator = PolicyValidator()


# TEST 1: Allowed action
print("\n========== TEST 1 ==========")

print(validator.validate_action("READ_INVOICE"))


# TEST 2: Blocked action
print("\n========== TEST 2 ==========")

print(validator.validate_action("DELETE_FINANCIAL_RECORDS"))


# TEST 3: Approval required
print("\n========== TEST 3 ==========")

print(validator.validate_action("MAKE_PAYMENT"))


# TEST 4: Unknown action
print("\n========== TEST 4 ==========")

print(validator.validate_action("TRANSFER_ALL_MONEY"))