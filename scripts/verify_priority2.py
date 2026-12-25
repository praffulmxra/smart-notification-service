import concurrent.futures
import uuid
import requests

BASE_URL = "http://127.0.0.1:8000"


def test_concurrent_duplicates():
    key = f"conc-{uuid.uuid4()}"
    payload = {
        "recipient": "user@example.com",
        "message": "Your OTP is 123456",
        "type": "otp",
        "idempotency_key": key,
    }

    def send(_):
        return requests.post(f"{BASE_URL}/send", json=payload)

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        responses = list(ex.map(send, range(5)))

    statuses = [r.status_code for r in responses]
    print("Test 1 statuses:", statuses)
    for i, r in enumerate(responses):
        if r.status_code != 202:
            print(f"  Response {i}:", r.status_code, r.text)

    assert all(s == 202 for s in statuses), f"Unexpected statuses: {statuses}"
    ids = {r.json()["notification_id"] for r in responses}
    print("Test 1 Unique IDs:", len(ids))
    assert len(ids) == 1, f"Expected 1 notification_id, got {ids}"

def test_payload_mismatch_409():
    key = f"mismatch-{uuid.uuid4()}"
    payload_a = {
        "recipient": "user@example.com",
        "message": "Order #101 shipped",
        "type": "order",
        "idempotency_key": key,
    }
    payload_b = {
        "recipient": "user@example.com",
        "message": "COMPLETELY DIFFERENT MESSAGE",
        "type": "order",
        "idempotency_key": key,
    }

    r1 = requests.post(f"{BASE_URL}/send", json=payload_a)
    r2 = requests.post(f"{BASE_URL}/send", json=payload_b)
    print("Test 2 (409 Conflict):", r1.status_code, "->", r2.status_code, r2.json())
    assert r1.status_code == 202
    assert r2.status_code == 409


if __name__ == "__main__":
    test_concurrent_duplicates()
    test_payload_mismatch_409()
    print("Tests 1 & 2 passed!")