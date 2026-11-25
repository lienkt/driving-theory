---
name: db-migration
description: Use when a task changes SQLAlchemy models, tables, columns, indexes, enums or constraints, i.e. anything that needs a new Alembic migration.
---

# Database migration

**Rules:**
- Never edit or delete existing files in `backend/alembic/versions/`.
- Never run `alembic downgrade`, `DROP` or `TRUNCATE`, and never delete data, without the owner's approval.
- Schema changes always need approval (SPEC_BOUNDARIES.md §3).

1. **Describe the change in plain words.** Say which tables, columns and constraints change and what happens to existing rows. Get approval before touching code.
2. **Change the model** in `backend/app/models/`. This is a protected area, so the edit will ask.
3. **Generate the migration** (asks):
   `cd backend && uv run alembic revision --autogenerate -m "<short_snake_case_name>"`
4. **Review the new file.** Autogenerate often gets these wrong:
   - enum and array type changes
   - check and partial-unique constraints
   - server defaults
   - renamed columns, which show up as a drop plus an add

   Fix problems in the **new** file only. Make sure the `downgrade()` function reverses `upgrade()`.
5. **Print the SQL** for just the new migration (asks):
   `cd backend && uv run alembic upgrade <previous_rev>:<new_rev> --sql`
   (`upgrade head --sql` prints every migration from the start.)
6. **Stop and show me:**
   - the migration file
   - the SQL
   - the effect on existing data

   Wait for approval.
7. **Apply it to the local dev database** (asks): `make migrate`.
8. **Test:** run `cd backend && uv run pytest`. If content tables changed, also run `make import-content` (asks).
9. **Update CONTEXT.md §3** (Database schema) to match.
10. **Summarise:**
    - what changed and the new revision id
    - how to roll back. The preferred way is a new forward migration that reverses the change. `alembic downgrade` only runs with the owner's approval, and only the owner can run it, because agents are blocked from it.
