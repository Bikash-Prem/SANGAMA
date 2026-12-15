"""Triggers that make the advance ledger append-only: an entry is never changed and never deleted."""

from __future__ import annotations

from sqlalchemy import DDL, event

PG_FUNCTION = """
CREATE OR REPLACE FUNCTION sangama_advance_ledger_guard() RETURNS trigger AS $$
BEGIN
  RAISE EXCEPTION 'the advance ledger is append-only';
END $$ LANGUAGE plpgsql
"""
PG_TRIGGER = ("CREATE TRIGGER advance_entries_guard BEFORE UPDATE OR DELETE ON advance_entries "
              "FOR EACH ROW EXECUTE FUNCTION sangama_advance_ledger_guard()")
PG_DROP = ["DROP TRIGGER IF EXISTS advance_entries_guard ON advance_entries",
           "DROP FUNCTION IF EXISTS sangama_advance_ledger_guard()"]
SQLITE_UPDATE = ("CREATE TRIGGER advance_entries_no_update BEFORE UPDATE ON advance_entries "
                 "BEGIN SELECT RAISE(ABORT, 'the advance ledger is append-only'); END")
SQLITE_DELETE = ("CREATE TRIGGER advance_entries_no_delete BEFORE DELETE ON advance_entries "
                 "BEGIN SELECT RAISE(ABORT, 'the advance ledger is append-only'); END")
SQLITE_DROP = ["DROP TRIGGER IF EXISTS advance_entries_no_update", "DROP TRIGGER IF EXISTS advance_entries_no_delete"]


def statements(dialect: str) -> list[str]:
    if dialect == "postgresql":
        return [PG_FUNCTION, PG_TRIGGER]
    if dialect == "sqlite":
        return [SQLITE_UPDATE, SQLITE_DELETE]
    return []


def attach(table) -> None:
    for dialect in ("postgresql", "sqlite"):
        for stmt in statements(dialect):
            event.listen(table, "after_create", DDL(stmt).execute_if(dialect=dialect))
