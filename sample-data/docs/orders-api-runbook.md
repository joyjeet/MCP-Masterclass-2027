# Orders API runbook (fictional — Contoso Orders)

## Symptoms that page on-call
- HTTP 5xx above 5% for 5 minutes.
- `DB_POOL_TIMEOUT` errors: requests wait for a database connection and time out.

## First checks
1. Check `db-connection-pool` health. If the pool is exhausted, look for slow downstream calls that hold connections.
2. Check the `payments-dependency` latency. Orders holds a DB connection while it waits for payments (known design debt, see WI-1002).
3. Check recent changes in the change calendar.

## Mitigations
- Temporary: raise pool size from 100 to 150 only if the database CPU is below 60%.
- Preferred: release the DB connection before calling payments (tracked in WI-1002).
- Escalate to sev2 when availability is below 95% for 15 minutes.
