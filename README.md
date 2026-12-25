# engineering-ops-db

Python 3.12 and SQLite toolkit for tracking departments, employees, cloud services, incidents, and an audit log.

## Setup

```bash
pip install -e ".[dev]"
```

## CLI usage

Print budget and reliability tables against a temporary seeded database:

```bash
engineering-ops-db
```

Persist to a file and filter output as JSON:

```bash
engineering-ops-db --db company_ops.db --dept ENG --role Platform --open-incidents --audit-limit 10 --json
```

Seeding checks for existing department codes, so running the CLI repeatedly against the same `.db` file will not duplicate sample rows.

## Design choices

- SQLite leaves foreign keys off by default per connection, so `CompanyDatabaseManager` enables `PRAGMA foreign_keys = ON` on connect and after schema init.
- `get_department_budget_summary()` sums employee payroll and annualised cloud costs in separate CTEs before joining onto `departments`. Joining both tables directly in one `SELECT` would multiply salary rows when a department owns more than one service.
- `get_service_reliability_summary()` averages `duration_minutes` only across rows with `resolved = 1`, so open incidents do not pull down the average recovery time.
- Writes (`hire_employee`, `transfer_employee`, `deactivate_employee`, `update_service_status`, `log_incident`, `resolve_incident`) write their matching `audit_log` row in the same transaction.

## Tests

```bash
ruff check .
pytest -v
```

## Limitations

- Single-writer SQLite library with no migration system beyond the initial `schema.sql`.
- Salaries are stored as integer GBP while cloud costs use `NUMERIC`; switching both to integer pence would make precision consistent.
