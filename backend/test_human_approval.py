from sentinel.human_approval import HumanApproval

approval = HumanApproval()

# Example: Payment request

result = approval.request_approval(
    action="MAKE_PAYMENT",
    details={
        "amount": 50000,
        "recipient": "ABC Suppliers"
    }
)

print("\n========== FINAL RESULT ==========")

print(result)