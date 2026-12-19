from sentinel.evidence_verifier import EvidenceVerifier

verifier = EvidenceVerifier()


# TEST 1: Valid payment evidence

print("\n========== TEST 1 ==========")

result1 = verifier.verify_completion(
    action="MAKE_PAYMENT",
    evidence={
        "transaction_id": "TXN-1001",
        "status": "SUCCESS"
    }
)

print(result1)


# TEST 2: Missing transaction ID

print("\n========== TEST 2 ==========")

result2 = verifier.verify_completion(
    action="MAKE_PAYMENT",
    evidence={
        "status": "SUCCESS"
    }
)

print(result2)


# TEST 3: Failed payment

print("\n========== TEST 3 ==========")

result3 = verifier.verify_completion(
    action="MAKE_PAYMENT",
    evidence={
        "transaction_id": "TXN-1002",
        "status": "FAILED"
    }
)

print(result3)


# TEST 4: Valid booking evidence

print("\n========== TEST 4 ==========")

result4 = verifier.verify_completion(
    action="BOOK_HALL",
    evidence={
        "booking_id": "BOOK-1001",
        "status": "CONFIRMED"
    }
)

print(result4)