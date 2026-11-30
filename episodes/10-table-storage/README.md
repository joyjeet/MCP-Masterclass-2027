# Episode 10: Durable Approvals, Idempotency and an Outbox on Azure Table Storage

> Part 2 (Azure) · Difficulty: advanced · about 22 min video, 60–90 min hands-on · uses the Episode 6 storage account
> Starting tag: `ep10-start` · Solution tag: `ep10-end` (both added after Episode 9 is published, to keep the tags in
> order; until then use `main`) · Video: link added when public

## Learning objectives
1. Move Part 1's approval and idempotency rules from SQLite to **Azure Table Storage** without weakening them.
2. Use an **entity group transaction** correctly: one PartitionKey, at most 100 operations, at most 4 MiB, all or nothing.
3. Use **ETags** (If-Match) for optimistic concurrency, and handle **412** by re-reading, never by overwriting.
4. Bind idempotency to **actor + operation + target + payload**, so a lost response can be retried safely and a reused key
   reveals nothing to another caller.
5. Publish side effects with a transactional **outbox** (at-least-once; consumers deduplicate by event id).
6. Say precisely what is atomic and what is not: **there is no transaction across partitions or tables.**


> **Windows PowerShell:** every Azure CLI command of this episode, in PowerShell 7 syntax, is in
> [`docs/azure-deployment/POWERSHELL.md`](../../docs/azure-deployment/POWERSHELL.md) (not executed in the course run; the bash commands here were).

## Prerequisites
- Episode 6 storage account (shared keys disabled), or `git checkout ep10-start`.
- Python 3.13 with uv.

| Platform | Tested |
|---|---|
| macOS | **yes** (real Azure Table Storage, East US, 2026-11-30) |
| Linux / Windows | not run (pure Python; offline tests run in CI on all three) |

## Step 1: one partition, five row types
[`src/table-store/workitem_store/store.py`](../../src/table-store/workitem_store/store.py) keeps one project in one partition
(`contoso-orders`):

| RowKey | What | Written by |
|---|---|---|
| `APPROVAL\|<id>` | approval bound to the payload hash (`devops_core.canonical.binding_hash`), approver, state, expiry | a **human** tool outside MCP |
| `COUNTER\|wi` | next work-item number | the transaction (ETag) |
| `WI\|<id>` | the work item | the transaction |
| `IDEM\|<key>` | which item a key produced, for which **actor** and payload hash | the transaction |
| `OUTBOX\|<event id>` | the event to publish after commit | the transaction |

`create_work_item()` first checks the request:
- `IDEM` decides between a retry and a conflict;
- then the approval must be issued, bound to the same payload, not expired, and **not approved by the requester**.

It then commits **one** entity group transaction with five operations:

```text
replace APPROVAL (If-Match)   replace COUNTER (If-Match)   create WI   create IDEM   create OUTBOX
```
If another writer changed the approval or the counter first, the service answers 412 and nothing is written. The function
re-reads (at most 3 attempts) and decides again.

## Step 2: the infrastructure
[`infrastructure/tables/main.bicep`](../../infrastructure/tables/main.bicep) creates:
- the `workitems` table in the **existing** storage account;
- one role assignment, Storage Table Data Contributor, on **that** account for you.

```bash
ME=$(az ad signed-in-user show --query id -o tsv)
az deployment group create -g "$RG" -f infrastructure/tables/main.bicep -p storageAccountName=stmcpcourse$SUFFIX learnerPrincipalId=$ME --mode Incremental
```
- **Expected:** two creates.
- **Actual:** two creates.
- Data-plane roles take time to propagate. The course run got `AuthorizationPermissionMismatch` for about 60 seconds.

## Step 3: offline tests (a model, not evidence about Azure)
`FakeTables` in [`backend.py`](../../src/table-store/workitem_store/backend.py) models the **documented** rules, so the store
logic can be tested anywhere. The tests cover atomicity, retries, payload and actor binding, self-approval, two concurrent
writers, a stale ETag, a cross-partition refusal and the outbox.

```bash
cd src/table-store && uv sync --locked && uv run pytest -q tests
```
**Actual (at capture):** 10 passed ([`pytest-table-store`](evidence/captures/pytest-table-store.json)). Passing tests against a fake prove
the logic, **not** the service: Step 4 runs the same code against the real service.

## Step 4: the live demo against real Table Storage
```bash
TABLE_ENDPOINT=https://stmcpcourse$SUFFIX.table.core.windows.net uv run python demo.py
```

| # | Scenario | Expected | Actual ([`live-table-demo`](evidence/captures/live-table-demo.json)) |
|---|---|---|---|
| 1 | create with a valid approval | `created: true` | `WI-2003`, `created: true` (ids continue from earlier runs) |
| 2 | retry with the same key (a lost response) | the original item, `created: false` | `WI-2003`, `created: false` |
| 3 | same key, different payload | `IDEMPOTENCY_CONFLICT` | `IDEMPOTENCY_CONFLICT` |
| 4 | two writers, one approval, different keys | exactly one item; the other is refused | `WI-2004` created; the other got `APPROVAL_INVALID` (approval consumed) |
| 5 | a transaction containing a stale ETag | 412, and **no** operation from it applied | `412 UpdateConditionNotSatisfied`; the side row was not written; the value is unchanged |
| 6 | a batch with two PartitionKeys | refused; nothing written | refused **by the SDK before sending** ("Partition Keys in the batch must all be the same."); nothing written |
| 7 | drain the outbox | each event published once, then deleted with If-Match | 2 events drained |

Row 6 shows the client library enforcing the rule. The service enforces the same rule: a transaction can only contain
entities from one partition, which is why there is no cross-partition atomicity to rely on.

## What is NOT atomic, and what to do about it
- **Different partitions or tables:** no transaction spans them. Keep everything that must change together in one partition,
  or use the outbox plus an idempotent consumer and a reconciliation job.
- **Publish, then delete the outbox row:** a crash in between republishes on the next run. That is at-least-once delivery,
  so consumers must deduplicate by event id (here, the idempotency key).
- **One partition is one hot spot.** That is fine for one project's work items, not for a whole tenant.


## Capstone: the whole chain, live
Foundry → API Management → Azure Functions → MCP tools + Table Storage, with a human approval in the middle and
15 security and correctness checks: [`CAPSTONE.md`](CAPSTONE.md). It needs Episode 9's API Management deployment.

## Troubleshooting
These are real problems from building this episode, plus common ones.

| Symptom | Likely cause | Diagnose | Fix | Verify |
|---|---|---|---|---|
| `AuthorizationPermissionMismatch` (403) right after deployment | the data-plane role has not propagated | the role is listed in `az role assignment list --scope <storage id>` | wait (about 60 s in the course run); do not add broader roles | `get` succeeds |
| `KeyBasedAuthenticationNotPermitted` | a connection string or account key with shared keys disabled | which credential you pass | use an Entra credential (`AzureCliCredential`) | requests succeed |
| `ValueError: Partition Keys in the batch must all be the same` | a cross-partition batch | the PartitionKeys in your operations | redesign so that what must change together shares a partition | one PartitionKey |
| `UpdateConditionNotSatisfied` (412) in a loop | retrying with the old ETag | do you re-read before retrying? | re-read, decide again, cap the attempts | at most 3 attempts |
| duplicate downstream events | at-least-once outbox | the same event id twice | deduplicate by event id in the consumer | each id processed once |

## Exercise
[`exercises/10`](../../exercises/10/README.md): `close_work_item` with an ETag, idempotency and the outbox in one transaction.
Solution: [`solutions/10`](../../solutions/10/) (tested).

## Cleanup
The table lives in the Episode 6 storage account: deleting the resource group removes it.

## Official documentation
- Entity group transactions: https://learn.microsoft.com/rest/api/storageservices/performing-entity-group-transactions
- Table service data model and ETags: https://learn.microsoft.com/rest/api/storageservices/understanding-the-table-service-data-model
- Azure Tables client library for Python: https://learn.microsoft.com/python/api/overview/azure/data-tables-readme
