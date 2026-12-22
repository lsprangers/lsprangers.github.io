# Workflow scheduler PostgreSQL integration tests

Tests use real PostgreSQL and intentionally clear all five scheduler tables before and after each case. Use only an isolated, disposable database

## Requirements

1. Install your project wheel or run from the Poetry environment, with `fastapi`, `psycopg`, `pyhocon`, and `pytest` available.
2. Initialize the disposable database using `src/event_scheduler/sql/schema.sql`.
3. Make `reference.conf` point at your disposable PostgreSQL instance and set `DB_PASSWORD`.
4. Set `SCHEDULER_TEST_DB=1` to confirm you are pointing at a disposable test database. This is a safety confirmation, **not** a guarantee; verify `reference.conf` yourself.
5. Run: `poetry run pytest -q tests/test_scheduler.py`

## Required application interfaces

- `event_scheduler.api`: `RunRequest`, `run_job(job_id, request)`, `complete_execution(run_id)`, `fail_execution(run_id)`.
- `event_scheduler.scheduler`: `poll_once()`, `handle_dispatch_requested(cursor, run_id)`, `handle_execution_completed(cursor, run_id)`, `handle_execution_failed(cursor, run_id)`.
- `event_scheduler.db`: `get_connection()` context manager.
- `event_scheduler.utils`: `load_sql(filename)`.

The suite intentionally assumes your completion/failure handlers accept the **poller's cursor** and requeue existing queued jobs as agreed. If your local files haven't been updated yet, those tests will fail; the failures identify integration work, not a reason to weaken assertions.

## Concurrency limitations

The two-connection tests force deterministic `READ COMMITTED` ordering, check row-lock contention with `lock_timeout`, and verify committed reservation visibility. They **do not** prove a second, blocked synchronous Python call resumes automatically after the first transaction commits. That specific behavior needs one test using threads or async psycopg connections. The suite does not claim to be a complete concurrency stress test.

## SQL organization

All test SQL is in `tests/sql/*.sql`. No SQL is embedded in Python. The production SQL is loaded from `src/event_scheduler/sql/*.sql` through your existing `load_sql()` utility.
