class EvidenceVerifier:

    def verify_completion(self, action, evidence):

        print("\n========== SENTINEL EVIDENCE VERIFIER ==========")

        print("ACTION:", action)

        requirements = {
            "MAKE_PAYMENT": {
                "reference_id": "transaction_id",
                "expected_status": "SUCCESS"
            },

            "BOOK_HALL": {
                "reference_id": "booking_id",
                "expected_status": "CONFIRMED"
            },

            "SEND_EMAIL": {
                "reference_id": "message_id",
                "expected_status": "SENT"
            }
        }

        if action not in requirements:
            return {
                "verified": False,
                "reason": "Unknown action"
            }

        required = requirements[action]

        reference_field = required["reference_id"]
        expected_status = required["expected_status"]

        if not evidence.get(reference_field):
            return {
                "verified": False,
                "reason": "Required reference ID is missing"
            }

        if evidence.get("status") != expected_status:
            return {
                "verified": False,
                "reason": "Service status does not confirm completion"
            }

        print("EVIDENCE VERIFIED!")

        return {
            "verified": True,
            "status": "COMPLETED",
            "reference_id": evidence[reference_field]
        }