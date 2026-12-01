# Chapter 10: answers

**MCP-10-Q1** — D. Five operations on rows with the same PartitionKey, under 100 operations and 4 MiB, each entity once.

All entities must share one PartitionKey, the batch is limited to 100 operations and 4 MiB, and each entity can appear only once. Nothing spans partitions or tables.

**MCP-10-Q2** — A. The service answers 412 and neither operation is applied.

The transaction is all or nothing. The live demo recorded 412 UpdateConditionNotSatisfied with side_row_written false and the original value unchanged.

**MCP-10-Q3** — D. IDEMPOTENCY_CONFLICT, revealing nothing about A's request.

The IDEM row stores the actor and the payload hash. A different actor (or a different payload) with the same key is a conflict, so B learns nothing about A's item.

**MCP-10-Q4** — False

Self-approval refusal is covered by offline tests only. In the lab the human has no Requester role and the agent has no Approver role, so the case cannot be set up live without granting both roles to one identity.

**MCP-10-Q5** — B. So that a model with MCP access cannot approve anything: only the Azure CLI client with the DevOps.Approver role passes the gateway policy for that API.

The approvals-api policy admits only the Azure CLI client with DevOps.Approver; the agent's token gets 401 there (check S7). The backend re-checks the role and refuses self-approval.

**MCP-10-Q6** — A. Sends a notification; spending continues until you act.

Budgets notify. They do not stop spending, which is why the course deletes the dedicated group by exact name when the lab is done.

**MCP-10-Q7** — B. The batch spans two partitions; the SDK refuses it because entity group transactions need one PartitionKey.

The live demo recorded the same refusal: the SDK rejected the mixed-partition batch before sending, and nothing was written. Keep rows that must change together in one partition, or use the outbox.

**MCP-10-Q8** — C. Delete only your dedicated group by exact name after checking its course tags, purge the soft-deleted resources you name, and delete your app registrations by the object ids you recorded.

cleanup.sh enforces exact names, a tag check and typed confirmation, purges only named API Management and Foundry instances, and deletes app registrations by recorded object id. Entra objects are outside the resource group, so they need this separate step.

**MCP-10-Q9** — B. Re-read the entity, decide again on the fresh state with the new ETag, and cap the attempts (the store re-reads at most 3 times).

A 412 means the entity changed since it was read. Retrying with the stale ETag can never succeed; dropping If-Match would overwrite the other approver's decision. The store re-reads, re-decides and gives up after 3 attempts.

**MCP-10-Q10** — D. No: the outbox delivers at least once, so consumers must deduplicate by event id.

The work item and its outbox event commit in one transaction, and a separate dispatcher delivers events. If it crashes after sending and before marking the event done, it sends again. That is at-least-once delivery by design; consumers deduplicate by event id.
