# ADX OS — Dedicated Backup Role (`adx_os_backup`) & Provisioning Guide

## 1. Role Separation Matrix

| PostgreSQL Role | Responsibility | Privileges | Forbidden Actions |
|---|---|---|---|
| `adx_os_user` | Schema ownership, Alembic migrations, foundation seeding | Schema/table owner | Must never be reused by runtime API or automated backups |
| `adx_os_app` | FastAPI runtime DML (`DATABASE_URL`) | `NOSUPERUSER`, `NOBYPASSRLS`, explicit per-table DML (`SELECT, INSERT` only on `audit_logs`) | Cannot run DDL or read arbitrary system tables for backup |
| `adx_os_backup` | Read-only logical backups (`pg_dump -Fc`) | `LOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOINHERIT`, `NOREPLICATION`, `NOBYPASSRLS`; `SELECT` on `public` tables, `USAGE, SELECT` on `public` sequences | Zero `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, or DDL |

---

## 2. Provisioning `adx_os_backup`

1. Run [postgres-backup-role.sql](file:///c:/Users/altam/Downloads/adx-os/infrastructure/backup/postgres-backup-role.sql) connected to the target database as the migration/schema owner (`adx_os_user`) or cluster admin:
   ```bash
   psql -h 127.0.0.1 -U adx_os_user -d adx_os -f infrastructure/backup/postgres-backup-role.sql
   ```
2. Set a strong random credential out-of-band directly inside PostgreSQL (never put credentials in SQL files, Git, logs, or CLI arguments):
   ```sql
   \password adx_os_backup
   ```
3. Store the credential for the backup runner inside a `chmod 0600` `.pgpass` file (preferred) or inject `ADX_BACKUP_DB_PASSWORD` via a secret manager at runtime.
4. Verify role attributes:
   ```sql
   SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolinherit, rolreplication, rolbypassrls
   FROM pg_roles
   WHERE rolname = 'adx_os_backup';
   ```
   Expected result: `(adx_os_backup, true, false, false, false, false, false, false)`.

### Optional Schema Hardening (Separate From Backup Role Provisioning)

PostgreSQL 15+ revokes `CREATE` on schema `public` from `PUBLIC` by default for non-owners. For older clusters or explicit policy compliance, run the following once separately as the database/schema owner rather than coupling it to backup-role scripts:

```sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
```

---

## 3. Accounting for Future Tables & Sequences

`postgres-backup-role.sql` installs `ALTER DEFAULT PRIVILEGES IN SCHEMA public` (for both `CURRENT_USER` and `adx_os_user` when invoked by an admin) so tables and sequences created later by Alembic migrations automatically grant `SELECT` / `USAGE, SELECT` to `adx_os_backup`.

### Mandatory Post-Migration Verification Checklist

Whenever a future Alembic migration adds new tables, views, or sequences (or runs under a different role), verify coverage immediately after `alembic upgrade head`:

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_type = 'BASE TABLE'
  AND NOT has_table_privilege('adx_os_backup', quote_ident(table_schema) || '.' || quote_ident(table_name), 'SELECT');
```

If any rows are returned, re-run `GRANT SELECT ON ALL TABLES IN SCHEMA public TO adx_os_backup;` and `GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO adx_os_backup;`.

---

## 4. Encryption Key Custody & Retention Policy

- **Encryption before transfer:** Backups are created with `pg_dump -Fc` inside a restricted temporary directory, hashed (SHA-256), and encrypted via `age` using **only the public recipient key** (`age1...`). Private keys (`AGE-SECRET-KEY-...`) must never reside on the database or backup host.
- **Approved Retention Policy:**
  - `daily`: 30 days
  - `weekly`: 12 weeks
  - `monthly`: 12 months
  - `pre_migration`: 30 days (mandatory before `alembic upgrade`)
- **Environment Isolation:** Backups are written strictly under `<output_dir>/<environment>/<tier>/` so `development`/`test` artifacts can never mix with `staging`/`production` archives.
