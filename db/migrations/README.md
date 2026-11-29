# Migrations

The pilot uses `Base.metadata.create_all` (see `db/session.py`). Before production on PostgreSQL:

1. Add Alembic and generate the baseline from `db/models.py`.
2. Make the audit log append-only at the database level too, not only in the ORM:

```sql
CREATE FUNCTION refuse_event_change() RETURNS trigger AS $$
BEGIN RAISE EXCEPTION 'events are append-only'; END; $$ LANGUAGE plpgsql;
CREATE TRIGGER events_append_only BEFORE UPDATE OR DELETE ON events
  FOR EACH ROW EXECUTE FUNCTION refuse_event_change();
REVOKE UPDATE, DELETE, TRUNCATE ON events FROM sangama_app;
```

3. Keep `mandates.floor_paise` readable only by the app role. No reporting role may select it.
