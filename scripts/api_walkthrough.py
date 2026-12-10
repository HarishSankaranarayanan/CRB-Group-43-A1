"""Walk through the API against a RUNNING server and print every call.

Start the server first:   uvicorn app.main:app --host 127.0.0.1 --port 8000
Then run:                 python scripts/api_walkthrough.py
Save as evidence:         python scripts/api_walkthrough.py > evidence/api-walkthrough.txt

Uses a tree id with a timestamp so it can be run more than once on the same
database without hitting "already has an active inspection".
"""
import json
import os
import sys
import time

import httpx

BASE_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
TREE = f"T-{int(time.time()) % 100000:05d}"


def call(client: httpx.Client, method: str, path: str, body=None, expect=None) -> dict:
    """Make one call, print it like a transcript, and check the HTTP code."""
    response = client.request(method, path, json=body)
    print(f"\n>>> {method} {path}" + (f"  {json.dumps(body)}" if body else ""))
    print(f"<<< HTTP {response.status_code}")
    print(json.dumps(response.json(), indent=2))
    if expect is not None and response.status_code != expect:
        print(f"!!! expected HTTP {expect}, got {response.status_code}")
    return response.json()


def main() -> int:
    try:
        client = httpx.Client(base_url=BASE_URL, timeout=10)
        client.get("/")
    except httpx.ConnectError:
        print(f"Cannot reach {BASE_URL}. Start the API first: "
              "uvicorn app.main:app --host 127.0.0.1 --port 8000")
        return 1

    print(f"API walkthrough on {BASE_URL} with tree {TREE}")
    call(client, "GET", "/", expect=200)
    call(client, "POST", "/inspections", {
        "tree_id": TREE, "location": "Lake View Road", "finding": "split trunk",
        "severity": "CRITICAL", "exposure": "HIGH", "assigned_to": "Arun"}, expect=201)
    call(client, "GET", "/queue?limit=3", expect=200)
    call(client, "PATCH", f"/inspections/{TREE}/reassign",
         {"new_owner": "Priya", "reason": "Arun moved to storm duty"}, expect=200)
    call(client, "PATCH", f"/inspections/{TREE}/status", {"status": "IN_PROGRESS"}, expect=200)
    call(client, "GET", f"/inspections/{TREE}/history", expect=200)
    call(client, "POST", "/work-orders", {"tree_id": TREE}, expect=200)

    print("\n--- one failing call for each error code ---")
    call(client, "PATCH", "/inspections/T-NOPE/status", {"status": "COMPLETED"}, expect=404)
    call(client, "PATCH", f"/inspections/{TREE}/status", {"status": "OPEN"}, expect=409)
    call(client, "POST", "/inspections", {"tree_id": TREE}, expect=422)
    return 0


if __name__ == "__main__":
    sys.exit(main())
