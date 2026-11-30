# Database connection pool sizing guide (fictional)

A pool timeout usually means connections are **held too long**, not that the pool is too small.
Typical cause: a request keeps its connection open while it waits on a slow dependency.

Rules of thumb used by the fictional platform team:
- Pool size = (database cores × 2) + effective spindle count; Contoso Orders uses 100.
- Before growing the pool, measure connection hold time (p95). Above 500 ms points to a dependency wait.
- Never grow the pool past the database's `max_connections` minus 20% headroom.
