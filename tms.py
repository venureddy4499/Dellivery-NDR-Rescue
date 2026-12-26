"""One process shares a sliding request window for each sandbox key."""
import time
from collections import defaultdict, deque
from hashlib import sha256
from threading import Lock

import httpx

BASE = "https://d2fx6o52qv8n2b.cloudfront.net/v1"
windows = defaultdict(deque)
lock = Lock()


class TmsError(Exception):
    pass


def reserve(key_id):
    while True:
        with lock:
            calls = windows[key_id]
            now = time.monotonic()
            while calls and calls[0] <= now - 60:
                calls.popleft()
            if len(calls) < 30:
                calls.append(now)
                return
            delay = 60 - (now - calls[0])
        time.sleep(delay)


class TMS:
    def __init__(self, key):
        self.key = key
        self.key_id = sha256(key.encode()).hexdigest()

    def request(self, path, *, params=None, body=None, action_id=None):
        headers = {"Authorization": f"Bearer {self.key}"}
        method = "GET" if body is None else "POST"
        if method == "POST":
            if not action_id:
                raise ValueError("A write needs a stable action ID")
            headers["Idempotency-Key"] = action_id

        for attempt in range(4):
            reserve(self.key_id)
            delay = 0.5 * 2**attempt
            try:
                response = httpx.request(method, BASE + path, headers=headers,
                                         params=params, json=body, timeout=12)
            except httpx.TransportError:
                pass  # Timeout might mean a write succeeded but the reply was lost.
            else:
                if response.is_success:
                    return response.json() if response.content else {}
                if response.status_code == 429:
                    wait = response.headers.get("Retry-After", "60")
                    delay = max(delay, float(wait) if wait.isdecimal() else 60)
                elif response.status_code < 500:
                    raise TmsError(f"TMS rejected the request ({response.status_code})")
            if attempt < 3:
                time.sleep(delay)
        raise TmsError("TMS unavailable. Check the shipment before repeating an action.")

    def events(self):
        page = 1
        while page is not None:
            result = self.request("/ndr", params={"status": "open", "page": page, "per_page": 50})
            yield from result["data"]
            page = result["next_page"]

    def lookup(self, awb):
        result = self.request("/ndr", params={"status": "open", "awb": awb})
        return next((row for row in result["data"] if row["awb"] == awb), None)
