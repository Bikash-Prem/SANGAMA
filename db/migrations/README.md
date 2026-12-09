# Migrations

SANGAMA never creates a database. You provision PostgreSQL 16 and set `DATABASE_URL` in `.env`.

```bash
# apply the schema to your database
alembic upgrade head
# after changing db/models.py, generate a new revision against your DB and review it
alembic revision --autogenerate -m "describe change"
```

- `0001_initial_schema` creates every table, CHECK constraint, foreign key and index, plus
  (PostgreSQL only) triggers that refuse `UPDATE`, `DELETE` and `TRUNCATE` on `events`.
- Also revoke those privileges from the application role:
  `REVOKE UPDATE, DELETE, TRUNCATE ON events FROM sangama_app;`
- Keep `mandates.floor_paise` readable only by the app role. It is AES-GCM ciphertext at rest,
  but it should still not be selectable by reporting roles.
- The test suite checks that migrations produce exactly the ORM schema, using a throwaway
  in-memory SQLite database (nothing is written to disk).
