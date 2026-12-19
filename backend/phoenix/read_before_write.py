from phoenix.sqlite_store import SQLiteStore


class ReadBeforeWrite:

    def __init__(self):

        self.store = SQLiteStore()

        # Used for timeout simulation
        self.simulate_timeout_after_create = False

    def check_existing(self, operation_id):

        with self.store.connect() as connection:

            cursor = connection.execute("""
                SELECT booking_id, hall, date, amount, status
                FROM bookings
                WHERE booking_id = ?
            """, (operation_id,))

            row = cursor.fetchone()

        if row:

            return {
                "booking_id": row[0],
                "hall": row[1],
                "date": row[2],
                "amount": row[3],
                "status": row[4]
            }

        return None

    def execute_booking(self, operation_id, booking_data):

        print("\nCHECKING EXISTING BOOKING...")

        existing = self.check_existing(operation_id)

        if existing:

            print("EXISTING BOOKING FOUND!")

            return {
                "status": "already_exists",
                "booking": existing
            }

        print("NO EXISTING BOOKING FOUND.")
        print("CREATING NEW BOOKING...")

        booking = {
            "booking_id": operation_id,
            "hall": booking_data["hall"],
            "date": booking_data["date"],
            "amount": booking_data["amount"],
            "status": "confirmed"
        }

        with self.store.connect() as connection:

            connection.execute("""
                INSERT INTO bookings
                (booking_id, hall, date, amount, status)
                VALUES (?, ?, ?, ?, ?)
            """, (
                booking["booking_id"],
                booking["hall"],
                booking["date"],
                booking["amount"],
                booking["status"]
            ))

        # Simulate timeout after booking creation
        if self.simulate_timeout_after_create:

            self.simulate_timeout_after_create = False

            print("\nSIMULATING API TIMEOUT!")

            raise TimeoutError(
                "API timeout after booking creation"
            )

        return {
            "status": "success",
            "booking": booking
        }