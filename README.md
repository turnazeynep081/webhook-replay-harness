# webhook-replay-harness

Replays a recorded webhook stream (ndjson) against a small in-process
handler and prints the delivery ledger. Standard library only: the input
is a file, the output is deterministic, no network access anywhere.

## What it does

- verifies every delivery's signature as `md5(base64(json) + api_key)`
  over a canonical compact JSON body — the same formula the Heleket
  contract documents; a delivery with a wrong signature is recorded and
  never fulfils anything;
- keys fulfilment on the order, not the event: an order fulfils on the
  first delivery carrying `payment_status == "paid"` and
  `is_final == true`; a re-sent delivery, or a concurrent duplicate with
  a fresh `event_id`, is recorded and ignored;
- prints the delivery ledger — one line per delivery, then the counts —
  and does not write any file.

## Input format

One JSON object per line:

```json
{"event_id": "evt-1042-a2", "delivered_at": "2026-12-09T11:09:47Z", "sign": "…", "payload": {"type": "payment", "order_id": "order-1042", "payment_status": "paid", "is_final": true, "…": "…"}}
```

Record the payload verbatim; the verifier re-serializes it compactly
(`separators=(",", ":")`, UTF-8) before the base64 step, so a
pretty-printed or re-ordered payload will not verify against a sign
computed over the raw body.

## Usage

```
python harness.py fixtures/example-events.ndjson
python harness.py fixtures/example-events.ndjson --api-key replay-demo
```

Output for the worked fixture — a non-final update, the paid delivery,
then the same delivery re-sent three minutes later:

```
event        order      delivered_at           status     outcome
evt-1042-a1  order-1042 2026-12-09T11:02:14Z   process    recorded, not final
evt-1042-a2  order-1042 2026-12-09T11:09:47Z   paid       fulfilled
evt-1042-a2  order-1042 2026-12-09T11:12:03Z   paid       duplicate, ignored

3 deliveries, 1 fulfilment(s), 1 duplicate(s), 0 invalid signature(s)
```

The default `--api-key` is `replay-demo`, which is what the worked
fixture was signed with.

## Heleket webhook duplicate events — replay harness

That is what this repository is: a recorded stream is replayed through a small in-process handler, the ledger shows a re-sent delivery recorded and ignored, and the order fulfils exactly once. The signature-verification side lives in [heleket-webhook-signature](https://github.com/turnazeynep081/heleket-webhook-signature).

## License

MIT.
