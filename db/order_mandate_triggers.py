"""Database triggers that make an order mandate's terms permanent.

The application never updates terms, but a trigger means a bug, a script or a hand-typed SQL
statement cannot do it either. Rules (same on PostgreSQL and SQLite):
  * a row is never deleted;
  * order, maker, version, terms, private part, hash, author and creation time never change;
  * once signed, the signature, its time and its method never change;
  * a finished status (DECLINED, EXPIRED, SUPERSEDED, WITHDRAWN) never changes again;
  * a SIGNED row may only become SUPERSEDED or WITHDRAWN.
"""

from __future__ import annotations

from sqlalchemy import DDL, event

FINAL = "('DECLINED','EXPIRED','SUPERSEDED','WITHDRAWN')"

PG_FUNCTION = f"""
CREATE OR REPLACE FUNCTION sangama_order_mandate_guard() RETURNS trigger AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN
    RAISE EXCEPTION 'order mandates are never deleted';
  END IF;
  IF NEW.order_id IS DISTINCT FROM OLD.order_id OR NEW.maker_id IS DISTINCT FROM OLD.maker_id
     OR NEW.version IS DISTINCT FROM OLD.version OR NEW.terms_json::text IS DISTINCT FROM OLD.terms_json::text
     OR NEW.terms_hash IS DISTINCT FROM OLD.terms_hash OR NEW.private_enc IS DISTINCT FROM OLD.private_enc
     OR NEW.created_by IS DISTINCT FROM OLD.created_by OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
    RAISE EXCEPTION 'the terms of an order mandate cannot change; issue a new version';
  END IF;
  IF OLD.signature <> '' AND (NEW.signature IS DISTINCT FROM OLD.signature
     OR NEW.signed_at IS DISTINCT FROM OLD.signed_at OR NEW.signature_method IS DISTINCT FROM OLD.signature_method) THEN
    RAISE EXCEPTION 'a signature cannot change';
  END IF;
  IF OLD.status IN {FINAL} AND NEW.status <> OLD.status THEN
    RAISE EXCEPTION 'a finished order mandate cannot change status';
  END IF;
  IF OLD.status = 'SIGNED' AND NEW.status NOT IN ('SIGNED','SUPERSEDED','WITHDRAWN') THEN
    RAISE EXCEPTION 'a signed order mandate can only be superseded or withdrawn';
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql
"""
PG_TRIGGER = ("CREATE TRIGGER order_mandates_guard BEFORE UPDATE OR DELETE ON order_mandates "
              "FOR EACH ROW EXECUTE FUNCTION sangama_order_mandate_guard()")
PG_DROP = ["DROP TRIGGER IF EXISTS order_mandates_guard ON order_mandates",
           "DROP FUNCTION IF EXISTS sangama_order_mandate_guard()"]

SQLITE_DELETE = ("CREATE TRIGGER order_mandates_no_delete BEFORE DELETE ON order_mandates "
                 "BEGIN SELECT RAISE(ABORT, 'order mandates are never deleted'); END")
SQLITE_UPDATE = f"""
CREATE TRIGGER order_mandates_terms_fixed BEFORE UPDATE ON order_mandates
WHEN NEW.order_id IS NOT OLD.order_id OR NEW.maker_id IS NOT OLD.maker_id OR NEW.version IS NOT OLD.version
  OR NEW.terms_json IS NOT OLD.terms_json OR NEW.terms_hash IS NOT OLD.terms_hash
  OR NEW.private_enc IS NOT OLD.private_enc OR NEW.created_by IS NOT OLD.created_by OR NEW.created_at IS NOT OLD.created_at
  OR (OLD.signature <> '' AND (NEW.signature IS NOT OLD.signature OR NEW.signed_at IS NOT OLD.signed_at
      OR NEW.signature_method IS NOT OLD.signature_method))
  OR (OLD.status IN {FINAL} AND NEW.status <> OLD.status)
  OR (OLD.status = 'SIGNED' AND NEW.status NOT IN ('SIGNED','SUPERSEDED','WITHDRAWN'))
BEGIN SELECT RAISE(ABORT, 'the terms of an order mandate cannot change; issue a new version'); END
"""
SQLITE_DROP = ["DROP TRIGGER IF EXISTS order_mandates_no_delete", "DROP TRIGGER IF EXISTS order_mandates_terms_fixed"]


def statements(dialect: str) -> list[str]:
    if dialect == "postgresql":
        return [PG_FUNCTION, PG_TRIGGER]
    if dialect == "sqlite":
        return [SQLITE_DELETE, SQLITE_UPDATE]
    return []


def attach(table) -> None:
    """Create the triggers whenever the table is created from the models (tests, the in-memory demo)."""
    for dialect in ("postgresql", "sqlite"):
        for stmt in statements(dialect):
            event.listen(table, "after_create", DDL(stmt).execute_if(dialect=dialect))
