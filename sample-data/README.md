# Sample data — SYNTHETIC ONLY

Everything here describes **Contoso Orders**, a fictional organization. It is not a real Microsoft, customer or
employer incident. Values are fixed so tests and recordings are deterministic. All `observed_at` timestamps are
fictional and fixed. They are not the time of your run.

- `telemetry/health.json`: health checks for three fictional services
- `telemetry/errors.json`: error events used by `get_error_summary`
- `docs/`: allow-listed project documents (`index.json` is the allow-list). One document,
  `vendor-integration-notes`, deliberately contains a **planted prompt-injection** string for the Episode 4 security lab.
- `weather/`: offline fixtures for the Episode 3 warm-up weather server (shape loosely follows public forecast APIs; values invented)
