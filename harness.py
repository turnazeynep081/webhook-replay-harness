#!/usr/bin/env python3
"""Replay a recorded webhook stream against a small in-process handler.

The input is an ndjson file with one delivery per line::

    {"event_id": "...", "delivered_at": "...", "sign": "...", "payload": {...}}

Every signature is verified as ``md5(base64(json(payload)) + api_key)``
over a canonical compact JSON serialization (UTF-8, no spaces). Events
with a wrong signature are recorded and never fulfil anything.

The fulfilment key is the order, not the event: an order fulfils on the
first delivery whose payload carries ``payment_status == "paid"`` and
``is_final == true``; later deliveries of the same order are recorded as
duplicates and ignored, whatever their ``event_id``. Replaying the same
file twice produces the same delivery ledger, byte for byte.

Usage:
    python harness.py fixtures/example-events.ndjson --api-key replay-demo
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path


def load_deliveries(path):
    deliveries = []
    for lineno, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            deliveries.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"{path}:{lineno}: not valid JSON: {exc}")
    return deliveries


def verify_sign(delivery, api_key):
    payload = delivery.get("payload")
    if not isinstance(payload, dict) or not delivery.get("sign"):
        return False
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    encoded = base64.b64encode(body.encode("utf-8")).decode("ascii")
    expected = hashlib.md5((encoded + api_key).encode("utf-8")).hexdigest()
    return expected == delivery["sign"]


def replay(deliveries, api_key):
    ledger = []
    claimed = {}
    for delivery in deliveries:
        payload = delivery.get("payload") or {}
        order = payload.get("order_id", "<missing>")
        status = payload.get("payment_status", "<missing>")
        is_final = payload.get("is_final", False)
        if not verify_sign(delivery, api_key):
            outcome = "invalid signature, recorded only"
        elif claimed.get(order):
            outcome = "duplicate, ignored"
        elif status == "paid" and is_final:
            claimed[order] = True
            outcome = "fulfilled"
        else:
            outcome = "recorded, not final"
        ledger.append((delivery.get("event_id", "<missing>"), order,
                       delivery.get("delivered_at", "<missing>"), status, outcome))
    return ledger


def print_ledger(ledger, deliveries, api_key):
    width = max(len(row[1]) for row in ledger) if ledger else 5
    print(f"{'event':<12} {'order':<{width}} {'delivered_at':<22} {'status':<10} outcome")
    for event, order, at, status, outcome in ledger:
        print(f"{event:<12} {order:<{width}} {at:<22} {status:<10} {outcome}")
    fulfilled = sum(1 for row in ledger if row[4] == "fulfilled")
    invalid = sum(1 for row in ledger if row[4].startswith("invalid"))
    duplicates = sum(1 for row in ledger if row[4].startswith("duplicate"))
    print(f"\n{len(deliveries)} deliveries, {fulfilled} fulfilment(s), "
          f"{duplicates} duplicate(s), {invalid} invalid signature(s)")


def main():
    parser = argparse.ArgumentParser(description="Replay a recorded webhook stream.")
    parser.add_argument("events", help="ndjson file with one delivery per line")
    parser.add_argument("--api-key", default="replay-demo",
                        help="signing key the stream was recorded with")
    args = parser.parse_args()

    deliveries = load_deliveries(args.events)
    ledger = replay(deliveries, args.api_key)
    print_ledger(ledger, deliveries, args.api_key)
    return 0


if __name__ == "__main__":
    sys.exit(main())
