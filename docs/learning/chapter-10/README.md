# Chapter 10: DevOps capstone: approval, idempotency and Table Storage

_One partition, one transaction, one human approval, and an honest list of what is not atomic_

**Study guide (PDF):** [MCP_10_DevOps_Capstone_Study_Guide.pdf](../pdf/MCP_10_DevOps_Capstone_Study_Guide.pdf) · **Lab folder:** [episodes/10-table-storage](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/10-table-storage) · tags `ep10-start` → `ep10-end`

## Learning objectives
1. Implement a single-partition entity group transaction that consumes an approval, advances a counter and writes the work item, idempotency and outbox rows together, within the documented limits (one PartitionKey, at most 100 operations, at most 4 MiB).
2. Use ETags with If-Match for optimistic concurrency and handle 412 by re-reading and deciding again, with a bounded number of attempts.
3. Bind idempotency keys to actor and payload hash so a lost response can be retried safely and a reused key reveals nothing to another caller.
4. Trace the capstone flow (propose, human approval outside MCP, create, retry) across Foundry, API Management, Azure Functions and Table Storage, and state which checks were verified live and which only offline.
5. Apply the Azure lab lifecycle: your own subscription and dedicated resource group, a budget alert that only notifies, deletion by exact name and purge of soft-deleted resources.

![Propose, refuse before approval, human approval through a separate API, then one single-partition transaction.](../../architecture/diagrams/png/10-approval-idempotency.png)

_Propose, refuse before approval, human approval through a separate API, then one single-partition transaction._

![The verified capstone: Foundry, API Management (devops-mcp-http), Azure Functions and Table Storage. API Center is a catalog outside the path; Entra ID is a tenant service outside the resource group.](../../architecture/diagrams/png/11-azure-capstone.png)

_The verified capstone: Foundry, API Management (devops-mcp-http), Azure Functions and Table Storage. API Center is a catalog outside the path; Entra ID is a tenant service outside the resource group._

![The Azure lab lifecycle, from local tests to verified deletion.](../../architecture/diagrams/png/12-azure-lifecycle.png)

_The Azure lab lifecycle, from local tests to verified deletion._

## Concepts

### Entity group transactions

Azure Table Storage can commit several operations as one unit, an **entity group transaction**, under strict rules:
- every entity has the **same PartitionKey**;
- at most 100 operations and at most 4 MiB of payload;
- each entity appears at most once;
- the whole batch succeeds or fails together.

There is **no** transaction across partitions or tables. Design the row layout so that everything that must change
together shares one partition.

### ETags and optimistic concurrency

Every entity has an ETag. A replace or delete with that ETag (If-Match) fails with **412** if someone changed the
entity after you read it. Inside a transaction, one stale ETag fails the whole batch and nothing is written.

The correct response to 412 is to **re-read and decide again**, not to overwrite. The store caps this at 3
attempts and then reports `CONFLICT`.

### Idempotency bound to actor and payload

A client that loses a response retries with the **same** idempotency key. The `IDEM` row records which work item
that key produced, for which actor and for which payload hash. A retry from the same actor with the same payload
returns the original item with `created: false`. The same key with a different payload, or from a different actor,
is an `IDEMPOTENCY_CONFLICT` that reveals nothing about the original request.

### The transactional outbox is at-least-once

The side effect (publishing `work_item.created`) cannot be part of a Table Storage transaction, so the transaction
writes an `OUTBOX` row instead. A drainer publishes each event and then deletes the row with If-Match. A crash
between publish and delete republishes on the next run, so consumers must **deduplicate by event id**.

### A human approval the model cannot produce

In the capstone the agent (role `DevOps.Requester`) proposes a work item through MCP, which stores only a pending
`REQ` row. A **different person** with `DevOps.Approver` approves through `POST /approvals/{id}`, an HTTP API that
only the Azure CLI client with that role can reach through API Management. `create_work_item` reads the payload
back from the server-side request row, never from model arguments, and consumes the approval in the transaction.

### Verified live, verified offline, not claimed

- **Live (2026-11-30, East US, as recorded in CAPSTONE.md):** security checks S1-S8 8/8 and flow S9-S15 7/7.
- **Offline only:** self-approval refusal. In the lab the human has no Requester role and the agent has no Approver
  role, so it cannot be set up live without granting both roles to one identity.
- **Not claimed:** atomicity across partitions or services. Model behaviour in future runs.

## Lab steps (summary)

1. **One partition, five row types** — Read the row design and the promise the store makes about atomicity.
2. **Create the table and a scoped data role** — Add the workitems table to the existing storage account and give yourself Storage Table Data Contributor on that account only.
3. **Decide before writing** — Read the checks that run before the transaction: idempotency first, then the approval.
4. **One transaction, five operations, offline tests** — Commit the five operations together and test the rules with the FakeTables model.
5. **The same code against real Table Storage** — Run seven scenarios against the live service with an Entra credential.
6. **Drain the outbox, at least once** — Publish each event, then delete its row with If-Match.
7. **Capstone identities: agent, human, gateway** — Read how the backend reads the end user from the gateway's assertion in gateway mode.
8. **The human approval endpoint and the create tool** — See where the role checks, self-approval refusal and payload read-back happen.
9. **Run the capstone end to end** — Run the security checks S1-S8 and the flow S9-S15 through devops-mcp-http.
10. **Clean up and verify deletion** — Delete your own lab group by exact name, purge what you named, delete your own app registrations, and verify.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-10-Q1** (mcq, easy) Which batch can Azure Table Storage commit as one entity group transaction?
- A. Five operations on rows in two partitions of the same table.
- B. One operation on each of two tables in the same storage account.
- C. 150 inserts with the same PartitionKey.
- D. Five operations on rows with the same PartitionKey, under 100 operations and 4 MiB, each entity once.

**MCP-10-Q2** (predict output, medium) A transaction contains a replace with an ETag that is no longer current and a create of a new side row. What happens?
- A. The service answers 412 and neither operation is applied.
- B. The create is applied; the replace fails with 412.
- C. Both are applied, because ETags are advisory.
- D. The replace overwrites the newer value and the create is applied.

**MCP-10-Q3** (security scenario, hard) Caller B reuses an idempotency key that caller A already used, with the same payload. What does create_work_item return to B?
- A. A's work item with created false.
- B. A new work item, because the actor is different.
- C. A 412, because the key row has a newer ETag.
- D. IDEMPOTENCY_CONFLICT, revealing nothing about A's request.

**MCP-10-Q4** (true false, medium) The live capstone run on 2026-11-30 demonstrated that the backend refuses self-approval.
- A. True
- B. False

**MCP-10-Q5** (architecture, medium) Why is the approval step an HTTP API (POST /approvals/{id}) rather than an MCP tool?
- A. MCP cannot carry POST requests.
- B. So that a model with MCP access cannot approve anything: only the Azure CLI client with the DevOps.Approver role passes the gateway policy for that API.
- C. Because API Center can only register HTTP APIs.
- D. To avoid Table Storage transaction limits.

**MCP-10-Q6** (mcq, easy) What does an Azure budget alert on your lab resource group do when actual cost crosses its threshold?
- A. Sends a notification; spending continues until you act.
- B. Stops all resources in the group.
- C. Deletes the group.
- D. Moves the resources to a free tier.

**MCP-10-Q7** (identify error, easy) A learner's close operation batches a replace on PartitionKey contoso-orders and a create on PartitionKey audit-log, and receives ValueError before any request is sent. What is the problem?
- A. The storage account has shared keys disabled.
- B. The batch spans two partitions; the SDK refuses it because entity group transactions need one PartitionKey.
- C. The ETag is stale.
- D. The table name is wrong.

**MCP-10-Q8** (configuration, medium) Which cleanup approach matches the course's rules?
- A. Delete every resource group whose name contains mcp.
- B. Delete the app registrations first by display name search.
- C. Delete only your dedicated group by exact name after checking its course tags, purge the soft-deleted resources you name, and delete your app registrations by the object ids you recorded.
- D. Leave the group and rely on the budget alert.

**MCP-10-Q9** (identify error, hard) Two approvers act on the same draft. One transaction fails with 412 UpdateConditionNotSatisfied, and the code retries the same transaction with the same ETag in a loop. What should it do instead?
- A. Retry with the same ETag until it succeeds.
- B. Re-read the entity, decide again on the fresh state with the new ETag, and cap the attempts (the store re-reads at most 3 times).
- C. Drop If-Match so the write always succeeds.
- D. Split the transaction across two partitions.

**MCP-10-Q10** (architecture, hard) After a worker crash, a downstream consumer receives the same work-item-created event twice. Is the store broken?
- A. Yes: the entity group transaction failed to commit.
- B. Yes: Table Storage duplicated the row.
- C. No: but the producer should delete the outbox to prevent it.
- D. No: the outbox delivers at least once, so consumers must deduplicate by event id.

## Exercise: Close a work item with the same safety rules

Start from tag `ep10-end` and work in `src/table-store`. Write
`close_work_item(table, actor, work_item_id, resolution, idempotency_key)` that, in **one** entity group transaction:
- replaces `WI|<id>` with `state = "closed"` using the ETag you read (If-Match);
- creates `IDEM|<key>` bound to the actor and a hash of `{work_item_id, resolution}`;
- creates an `OUTBOX|<key>` event `work_item.closed`.

Test it with `FakeTables`, then explain why `WI|<id>` and `IDEM|<key>` must share a PartitionKey, and what you would
do if they could not.

No Azure access is needed: `FakeTables` models the documented rules. Optionally, run your function against your own
table with `AzureTables` before you delete your resource group.

Hints:
1. Check IDEM first, exactly like create_work_item.
2. On PreconditionFailed, re-read the work item; if it is closed, report ALREADY_CLOSED.
3. Use threads with FakeTables to simulate two closers.

Verify: `cd src/table-store && uv sync --locked && uv run pytest -q ../../solutions/10`

- Starter: [exercises/10/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/10/README.md)
- Test: [solutions/10/test_close_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/10/test_close_exercise.py)
- Solution: [solutions/10/test_close_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/10/test_close_exercise.py)
- Finished chapter code: tag [`ep10-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep10-end)

## Completion checklist
- [ ] I can list the four rules of an entity group transaction.
- [ ] I can explain why 412 is answered by re-reading, never by overwriting.
- [ ] The ten offline store tests pass in my checkout.
- [ ] My live demo shows created true, created false, IDEMPOTENCY_CONFLICT and a 412 with nothing written.
- [ ] I can explain why the outbox is at-least-once and what the consumer must do.
- [ ] I can state which capstone rules were verified live and which only offline.
- [ ] My lab resource group is deleted by exact name, named soft-deleted resources are purged, and my app registrations are gone.

## References
- [Performing entity group transactions](https://learn.microsoft.com/rest/api/storageservices/performing-entity-group-transactions)
- [Understanding the Table service data model](https://learn.microsoft.com/rest/api/storageservices/understanding-the-table-service-data-model)
- [Azure Tables client library for Python](https://learn.microsoft.com/python/api/overview/azure/data-tables-readme)
- [Create and manage budgets](https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets)
- [Delete a resource group](https://learn.microsoft.com/azure/azure-resource-manager/management/delete-resource-group)
- [API Management soft-delete](https://learn.microsoft.com/azure/api-management/soft-delete)
- [Recover or purge deleted Microsoft Foundry resources](https://learn.microsoft.com/azure/ai-services/recover-purge-resources)
