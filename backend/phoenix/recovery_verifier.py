class RecoveryVerifier:

    def verify_booking(self, requested_booking, recovered_booking):

        checks = {
            "booking_id": (
                requested_booking.get("booking_id")
                == recovered_booking.get("booking_id")
            ),
            "hall": (
                requested_booking.get("hall")
                == recovered_booking.get("hall")
            ),
            "date": (
                requested_booking.get("date")
                == recovered_booking.get("date")
            ),
            "amount": (
                requested_booking.get("amount")
                == recovered_booking.get("amount")
            ),
            "status": (
                recovered_booking.get("status") == "confirmed"
            )
        }

        verified = all(checks.values())

        return {
            "verified": verified,
            "checks": checks,
            "reason": (
                "Booking verified successfully"
                if verified
                else "Booking verification failed"
            )
        }