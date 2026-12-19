import requests

BASE = "http://127.0.0.1:8001"


def setup_function():
    # Runs before every test: wipe the simulator so each test starts clean
    requests.post(f"{BASE}/reset")


def test_timeout_without_key_creates_duplicate():
    # Turn on the failure: booking is saved, but the reply says "timeout"
    requests.post(f"{BASE}/faults", json={"timeout_after_success": True})

    body = {"hall_id": "H2", "date": "2027-01-20"}
    first = requests.post(f"{BASE}/booking", json=body)
    retry = requests.post(f"{BASE}/booking", json=body)  # a naive agent retries

    assert first.status_code == 504
    assert retry.status_code == 504

    truth = requests.get(f"{BASE}/debug/summary").json()
    assert truth["duplicate_bookings"] == 1  # the bug really happened


def test_timeout_with_key_prevents_duplicate():
    requests.post(f"{BASE}/faults", json={"timeout_after_success": True})

    body = {"hall_id": "H2", "date": "2027-01-20"}
    headers = {"Idempotency-Key": "conf-hall-001"}
    requests.post(f"{BASE}/booking", json=body, headers=headers)
    requests.post(f"{BASE}/booking", json=body, headers=headers)  # retry, same label

    truth = requests.get(f"{BASE}/debug/summary").json()
    assert truth["total_bookings"] == 1
    assert truth["duplicate_bookings"] == 0  # the label stopped it