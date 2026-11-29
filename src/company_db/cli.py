"""CLI entry point for inspecting tech company database reports."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections.abc import Sequence

from company_db.manager import CompanyDatabaseManager, seed_sample_company


def format_report_text(db: CompanyDatabaseManager) -> str:
    """Format department financial and service reliability reports for terminal output."""
    lines: list[str] = []
    lines.append("=== DEPARTMENT HEADCOUNT, PAYROLL & CLOUD BUDGET SUMMARY ===")
    lines.append(
        f"{'DEPT':<6} {'NAME':<24} {'STAFF':>5} {'PAYROLL':>12} {'CLOUD/YR':>12} {'REMAINING':>13}"
    )
    lines.append("-" * 76)

    for dept in db.get_department_budget_summary():
        lines.append(
            f"{dept.code:<6} {dept.name:<24} {dept.active_headcount:>5} "
            f"GBP {dept.annual_payroll_gbp:>8,} "
            f"GBP {dept.annual_cloud_spend_gbp:>8,.0f} "
            f"GBP {dept.remaining_budget_gbp:>9,.0f}"
        )

    lines.append("")
    lines.append("=== CLOUD SERVICE RELIABILITY & INCIDENT SUMMARY ===")
    lines.append(
        f"{'SERVICE':<20} {'DEPT':<6} {'STATUS':<13} {'INCIDENTS':>9} {'OPEN':>6} {'AVG MTTR':>10}"
    )
    lines.append("-" * 70)

    for svc in db.get_service_reliability_summary():
        lines.append(
            f"{svc.service_code:<20} {svc.department_code:<6} {svc.status:<13} "
            f"{svc.total_incidents:>9} {svc.open_incidents:>6} "
            f"{svc.avg_resolution_minutes:>7.1f} m"
        )

    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Tech company relational database manager (Python 3.12 + SQLite)"
    )
    parser.add_argument(
        "--db",
        default=":memory:",
        help="Path to SQLite database file (default: :memory:)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON report instead of formatted tables",
    )
    parser.add_argument(
        "--dept",
        default=None,
        help="Filter report output to a single department code (e.g. PLAT)",
    )
    parser.add_argument(
        "--audit-limit",
        type=int,
        default=0,
        help="Optional number of recent audit log entries to print",
    )
    parser.add_argument(
        "--role",
        default=None,
        help="Optional role keyword to filter active employees",
    )
    parser.add_argument(
        "--open-incidents",
        action="store_true",
        help="Include unresolved incidents ordered by severity",
    )
    args = parser.parse_args(argv)

    try:
        if args.audit_limit < 0:
            raise ValueError("--audit-limit must be non-negative.")

        with CompanyDatabaseManager(args.db) as db:
            db.init_schema()
            dept_count_row = db.conn.execute("SELECT COUNT(*) AS cnt FROM departments").fetchone()
            if dept_count_row is None or int(dept_count_row["cnt"]) == 0:
                seed_sample_company(db)
            dept_filter = args.dept.strip().upper() if args.dept else None
            employees = (
                db.search_employees(department_code=dept_filter, role_keyword=args.role)
                if args.role
                else None
            )
            open_incidents = (
                db.get_open_incidents(department_code=dept_filter)
                if args.open_incidents
                else None
            )
            if args.json:
                snapshot = db.export_snapshot()
                if dept_filter:
                    snapshot["departments"] = [
                        d for d in snapshot["departments"] if d["code"] == dept_filter
                    ]
                    snapshot["services"] = [
                        s for s in snapshot["services"] if s["department_code"] == dept_filter
                    ]
                if employees is not None:
                    snapshot["matching_employees"] = employees
                if open_incidents is not None:
                    snapshot["open_incidents"] = open_incidents
                if args.audit_limit > 0:
                    snapshot["recent_audit_logs"] = db.get_recent_audit_logs(limit=args.audit_limit)
                print(json.dumps(snapshot, indent=2))
            else:
                print(format_report_text(db))
                if employees is not None:
                    print("\n=== MATCHING ACTIVE EMPLOYEES ===")
                    for emp in employees:
                        print(f"  {emp['emp_code']} | {emp['full_name']} | {emp['role_title']} ({emp['department_code']})")
                if open_incidents is not None:
                    print("\n=== OPEN INCIDENTS ===")
                    for inc in open_incidents:
                        print(f"  [{inc['severity']}] {inc['service_code']} ({inc['department_code']}): {inc['summary']}")
                if args.audit_limit > 0:
                    print("\n=== RECENT AUDIT LOG ===")
                    for entry in db.get_recent_audit_logs(limit=args.audit_limit):
                        print(f"  [{entry['action']}] {entry['entity_ref']}: {entry['detail']}")
        return 0
    except (ValueError, sqlite3.Error, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
