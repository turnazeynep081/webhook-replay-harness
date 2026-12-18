# Replay duplicate webhooks locally with Python

What happens when the same paid event arrives twice? Run three sample deliveries through a local handler and inspect the decision for each one. The demo uses the Python standard library and a bundled fixture. It requires no account or network access.

## Try it from the repository root

```sh
python harness.py fixtures/example-events.ndjson
python harness.py fixtures/example-events.ndjson --api-key wrong-demo
```

| Run | Simulated fulfilments | Duplicates | Invalid signatures |
| --- | ---: | ---: | ---: |
| Default demo key | 1 | 1 | 0 |
| Wrong demo key | 0 | 0 | 3 |

The second run checks whether an invalid delivery can change the order state. All three deliveries fail verification before the handler can claim an order.

## What this demonstrates

The handler processes the file one line at a time. After the first valid final paid event, it ignores subsequent valid deliveries for that order ID. The in-memory record resets on every run. This example does not test concurrent workers or crash recovery. A fulfilled row is a simulated outcome. No goods or funds move.

## Input format

One JSON object per line:

```json
{"event_id": "evt-1042-a2", "delivered_at": "2026-12-09T11:09:47Z", "sign": "…", "payload": {"type": "payment", "order_id": "order-1042", "payment_status": "paid", "is_final": true, "…": "…"}}
```

Record the payload verbatim; the verifier re-serializes it compactly
(`separators=(",", ":")`, UTF-8) before the base64 step, so a
pretty-printed or re-ordered payload will not verify against a sign
computed over the raw body.

## Example ledger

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

## License

MIT.
