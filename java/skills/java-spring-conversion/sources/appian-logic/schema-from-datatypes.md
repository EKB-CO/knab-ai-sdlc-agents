# Schema from data types and stores

Appian keeps business data in tables behind data stores; each entity is described by a data type (CDT). Derive the
PostgreSQL schema from them, create it with Flyway, load it into the scratch database, and introspect it: the database is
the truth the entities map to (same as a Node source).

## Derivation

Per data store entity: table name `snake_case` of the entity's table or name; fields of its data type become columns
(`snake_case`); the declared primary key becomes the primary key, with an identity column when the entity says it is
generated. Type map:

| Appian | PostgreSQL |
|---|---|
| Text | `character varying(255)` |
| Integer | `integer` |
| Decimal | `numeric(19,4)` |
| Boolean | `boolean` |
| Date | `date` |
| Date and Time | `timestamp without time zone` (UTC) |
| Time | `time without time zone` |
| anything else | `character varying(255)` and a note |

Every guess goes to `schema-notes.md`: a type stored as text, an entity whose data type is not in the export, a missing
key. Relationships come from fields that reference another entity's key; do not invent foreign keys the export does not
show.

## Files

- `src/main/resources/db/migration/V1__init.sql` in the target (Flyway), idempotent per Flyway rules.
- `oracle/schema.md`: the introspected result from the scratch database (tables, columns, types, nullability, keys).
- Data migration scripts and a reconciliation script (counts per table) under `migration/` when the data must move.
  Scripts run on scratch databases only.

Add `org.flywaydb:flyway-core` and `org.flywaydb:flyway-database-postgresql` through the decisions (`data.persistence`)
and keep `ddl-auto: validate`.
