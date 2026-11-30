# Exercise 10: close a work item with the same guarantees

**Goal:** add a second write that is atomic, idempotent and concurrency-safe, inside ONE partition.

1. Start from tag `ep10-end`. `cd src/table-store && uv sync --locked`.
2. Write `close_work_item(table, actor, work_item_id, resolution, idempotency_key)` that, in **one** entity group transaction:
   - replaces `WI|<id>` with `state = "closed"` using the ETag you read (If-Match);
   - creates `IDEM|<key>` bound to the actor and a hash of `{work_item_id, resolution}`;
   - creates an `OUTBOX|<key>` event `work_item.closed`.
3. Test it with `FakeTables`:
   - a retry with the same key returns the original result (`closed: false`, no second outbox event);
   - two callers closing the same item with **different** keys: exactly one succeeds, and the other gets
     `ALREADY_CLOSED` after re-reading (never a lost update);
   - closing an unknown item gives `NOT_FOUND`, and nothing is written.
4. Explain why `WI|<id>` and `IDEM|<key>` must share a PartitionKey here, and what you would do instead if they could not
   (hint: the outbox and a reconciliation job; there is no cross-partition transaction).

Solution: `solutions/10/` (tested offline).
