# Payments dependency SLO and timeouts (fictional)

- SLO: p95 latency below 1,000 ms; availability 99.9%.
- Orders calls payments with a 3,000 ms timeout and **one** retry.
- Change CHG-2207 (fictional, 2027-01-12 07:55 UTC) switched payments settlement to a new query plan. Since then p95 is ~2,800 ms.
- If payments p95 exceeds 2,000 ms, consider rolling back the most recent payments change.
