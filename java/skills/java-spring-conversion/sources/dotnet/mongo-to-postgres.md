# MongoDB to PostgreSQL (slice-level artifact)

Applies when the profile sets `architecture.mongodb_target: postgresql` for data that lives in MongoDB today (`data.mongodb` decision
"after the shared migration"). It is a deliverable of the slice, recorded as a risk in `gates/decisions.md`, not a by-product of
code conversion.

## Steps

1. **Shapes.** From the oracle's data notes and the C# models, list per collection the fields, their types, and how
   often each occurs in a sample of documents (`db.collection.aggregate` samples on the scratch Mongo). Fields present in
   most documents become columns; fields that vary in shape or presence become `jsonb`.
2. **Schema.** One table per collection (or per embedded array that needs querying), snake_case names, primary key
   from `_id`, foreign keys from references the code follows. Write it as Flyway migrations
   (`src/main/resources/db/migration/V1__...sql`) in the target. Spring runs with `ddl-auto=validate`.
3. **Compatibility.** Collections that other applications still read are **must-stay-compatible**: keep names and
   field names (document the mapping), or keep MongoDB for them (`data.mongodb` stays and the Spring Data MongoDB
   option is chosen for that collection). Default: keep MongoDB for a shared collection; record it.
4. **Data move.** ETL scripts (SQL or small programs under `migration/`) that copy documents into tables, idempotent
   and rerunnable, and a **reconciliation** script that compares counts and checksums per table and reports
   differences. Run them against scratch Mongo and Postgres only; production runs belong to the team's process.
5. **Cut-over notes** in `.conversion/<slice>/data-migration.md`: order, downtime, rollback, what is verified.

## Rules

- Never run migrations against a real database from this workflow.
- Do not drop or alter source data. The ETL reads Mongo and writes Postgres.
- Record every guess (a field type chosen from a sample, a nullable decision) as an open question with the evidence.
