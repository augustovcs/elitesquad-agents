# Database

## Which rules apply

The provider decides. Look at the composition root: `UseNpgsql` means PostgreSQL, `UseSqlite` means SQLite (other
ORMs: the configured driver).

| Topic | SQLite | PostgreSQL |
|---|---|---|
| Case-insensitive names | `COLLATE NOCASE` on the column | `citext` column; a hand-written comparison casts the parameter (`{tag}::citext`) |
| Instants | stored as UTC by convention | `timestamptz`; a `DateTime` must be `Kind=Utc`; a day filter converts local midnight to UTC |
| Decimal sums | not summed in the database: sum in memory | `SUM` in the database |
| Subquery with `Take`, accent-insensitive search | not translated: split the query, join in code | translated |
| Concurrency | one writer; transactions wait for each other | READ COMMITTED; a queue takes its row with `FOR UPDATE SKIP LOCKED`; a read-then-write transaction (balance, next number) serializes on a key first |
| Hand-written SQL | plain identifiers | quote every identifier (`"StockEntries"`); cast `COUNT(*)` to `::int` |
| Backup before migration | copy the database file (`backups/pre-migration_*.db`) | `pg_dump -Fc` in the deploy script |
| Rollback of a data-losing migration | restore the file copy | drop, recreate, `pg_restore` of the update backup |
| Tests | a new database file in a temp folder per test factory | Testcontainers, one database per test class copied from a migrated template |

Crossing providers (SQLite to PostgreSQL or back) is a migration project of its own with a dedicated tool and
runbook, never a normal deploy.

## Rules for every provider

- One context, one migration history, sequential migration names.
- No cascade delete. Deleting is explicit and owned by the module (plus its extension-point participants).
- Read every generated migration. Dropping or rewriting data needs the user's approval and a backup.
- The server applies pending migrations on start; the backup is taken before, by the deploy (PostgreSQL) or the
  migrator (SQLite).
- Never point a test at the developer's database.
- Database files, dumps and keys are never versioned.
