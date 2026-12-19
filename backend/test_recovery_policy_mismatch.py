from phoenix.recovery_policy import RecoveryPolicy

policy = RecoveryPolicy()

# Test 1: Correct failure-action combination
print("\nTEST 1: Valid combination")

valid_failure = {
    "type": "SERVICE_UNAVAILABLE",
    "action": "RETRY_WITH_BACKOFF"
}

result1 = policy.evaluate(valid_failure)
print(result1)

assert result1["allowed"] is True


# Test 2: Incorrect failure-action combination
print("\nTEST 2: Invalid combination")

invalid_failure = {
    "type": "AUTHENTICATION_ERROR",
    "action": "RETRY_WITH_BACKOFF"
}

result2 = policy.evaluate(invalid_failure)
print(result2)

assert result2["allowed"] is False
assert result2["decision"] == "BLOCK"


print("\nALL POLICY MISMATCH TESTS PASSED!")