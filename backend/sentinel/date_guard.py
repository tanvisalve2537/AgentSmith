from datetime import datetime


class DateGuard:

    def check_date(self, requested_date, start_date, end_date):

        print("\n========== SENTINEL DATE GUARD ==========")

        # Convert strings into date objects
        requested = datetime.strptime(requested_date, "%Y-%m-%d").date()

        start = datetime.strptime(start_date, "%Y-%m-%d").date()

        end = datetime.strptime(end_date, "%Y-%m-%d").date()

        print("Requested Date:", requested)
        print("Allowed Start Date:", start)
        print("Allowed End Date:", end)

        # Check date restrictions
        if start > end:
            return {
                "allowed": False,
                "reason": "Invalid permitted date range"
            }

        if requested < start or requested > end:

            print("DATE RESTRICTION VIOLATED!")

            return {
                "allowed": False,
                "reason": "Requested date is outside the permitted range"
            }

        print("DATE APPROVED!")

        return {
            "allowed": True,
            "reason": "Date is within the permitted range"
        }