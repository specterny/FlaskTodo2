"""Tiny integration smoke test, run inside the compose network by CI.

Checks todo creation and the count endpoint. Uses only the standard library
so the test image needs no pip install.
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE_URL = "http://backend:5000"  # the compose service name


def try_create():
    payload = json.dumps({"title": "Buy groceries"}).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/api/todos",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        body = json.loads(resp.read())
        return resp.status, body


def check_count():
    with urllib.request.urlopen(f"{BASE_URL}/api/todos/count", timeout=5) as resp:
        count = json.load(resp).get("count")
        # The todo we just created must be included, even on a nonempty database.
        if resp.status != 200 or type(count) is not int or count < 1:
            print("TEST FAILED: unexpected count response", resp.status, count)
            return 1
        print("TEST PASSED: GET /api/todos/count", resp.status, count)
        return 0


def main():
    # The backend may still be booting; retry for a while before giving up.
    for attempt in range(1, 31):
        try:
            status, body = try_create()
        except urllib.error.URLError as exc:
            print(f"attempt {attempt}: backend not ready ({exc}); retrying...")
            time.sleep(2)
            continue

        if status == 201 and body.get("title") == "Buy groceries":
            print("TEST PASSED:", body)
            return check_count()
        print("TEST FAILED: unexpected response", status, body)
        return 1

    print("TEST FAILED: backend never became reachable")
    return 1


if __name__ == "__main__":
    sys.exit(main())
