"""Create the database, tables and restricted role, then load the two CSVs.

Safe to re-run: existing rows are left alone, so statuses are never reset.
"""
import csv
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

ROOT = Path(__file__).resolve().parent
VENDOR_CSV = ROOT / "data" / "Payables Vendor Master.csv"
INVOICE_CSV = ROOT / "data" / "November Supplier Invoice Batch (120-invoice sample).csv"
RENAMED = {
    "remit_bank_account": "submitted_bank_account",
    "remit_routing_number": "submitted_routing_number",
}


def load_csv(cur, table: str, path: Path) -> int:
    """Insert every row as submitted. Blank cells become NULL."""
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        columns = [RENAMED.get(c, c) for c in reader.fieldnames]
        rows = [[v or None for v in row.values()] for row in reader]
    cur.executemany(
        sql.SQL("INSERT INTO {} ({}) VALUES ({}) ON CONFLICT DO NOTHING").format(
            sql.Identifier(table),
            sql.SQL(", ").join(map(sql.Identifier, columns)),
            sql.SQL(", ").join([sql.Placeholder()] * len(columns)),
        ),
        rows,
    )
    return cur.rowcount


def create_database_and_role(conn, dbname: str, role: str, password: str) -> None:
    """Both are server-wide, so a lock keeps simultaneous setups from colliding."""
    conn.execute("SELECT pg_advisory_lock(4001)")  # released when conn closes
    if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,)).fetchone():
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))
    name = sql.Identifier(role)
    if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)).fetchone():
        conn.execute(sql.SQL("CREATE ROLE {} LOGIN").format(name))
    conn.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(name, sql.Literal(password)))


def grant_app_role(cur, role: str) -> None:
    """The server's login: read, change invoices.status, append to the log."""
    name = sql.Identifier(role)
    for statement in (
        "REVOKE ALL ON vendors, invoices, payment_actions_log FROM {}",
        "GRANT SELECT ON vendors, invoices, payment_actions_log TO {}",
        "GRANT UPDATE (status) ON invoices TO {}",
        "GRANT INSERT (invoice_id, action, result, reason) ON payment_actions_log TO {}",
    ):
        cur.execute(sql.SQL(statement).format(name))


def setup(admin_url: str, app_url: str) -> dict[str, int]:
    dbname = conninfo_to_dict(admin_url)["dbname"]
    app = conninfo_to_dict(app_url)
    with psycopg.connect(make_conninfo(admin_url, dbname="postgres"), autocommit=True) as conn:
        create_database_and_role(conn, dbname, app["user"], app["password"])
    with psycopg.connect(admin_url) as conn, conn.cursor() as cur:
        cur.execute((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
        grant_app_role(cur, app["user"])
        return {
            "vendors": load_csv(cur, "vendors", VENDOR_CSV),
            "invoices": load_csv(cur, "invoices", INVOICE_CSV),
        }


if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    added = setup(os.environ["ADMIN_DATABASE_URL"], os.environ["DATABASE_URL"])
    print(f"Added {added['vendors']} vendors and {added['invoices']} invoices.")
