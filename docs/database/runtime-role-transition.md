# ADX OS — Audit Immutability & Least-Privilege Runtime Role Transition

## 1. Threat Model & Append-Only Audit Scope

Migration `004_audit_log_immutability.py` installs `prevent_audit_log_mutation()` and `trg_audit_logs_prevent_mutation` (`BEFORE UPDATE OR DELETE ON audit_logs`).

- **What this enforces**: Any ordinary application query, ORM call, or SQL `UPDATE`/`DELETE` executed against `audit_logs` is rejected by PostgreSQL (`ERRCODE 42501`), preserving all existing audit records while permitting `INSERT` and `SELECT`.
- **What this does not protect against alone**: A PostgreSQL superuser (`rolsuper = true`) can execute `ALTER TABLE audit_logs DISABLE TRIGGER`, `DROP TRIGGER`, or `TRUNCATE audit_logs`. Separating runtime execution onto a non-superuser role (`adx_os_app`) closes that gap for live API traffic, while encrypted offline/NAS backups cover host-level compromise.

---

## 2. Role Separation Model

| Role | Purpose | Privileges | Used By |
|---|---|---|---|
| `adx_os_user` *(owner / migration role)* | Schema migrations (`alembic`), foundation seeding, role/privilege administration | Table/schema owner | Deployment/migration jobs only |
| `adx_os_app` *(runtime role)* | FastAPI API & Owner bootstrap runtime queries | `NOSUPERUSER`, `NOBYPASSRLS`, `NOCREATEDB`, `NOCREATEROLE`, `NOINHERIT`, `NOREPLICATION`; explicit per-table DML grants (`SELECT, INSERT` only on `audit_logs`) | FastAPI runtime (`DATABASE_URL`) after transition |

*Note: New tables added in future migrations must grant explicit privileges to `adx_os_app` rather than relying on `ALTER DEFAULT PRIVILEGES`, keeping `audit_logs` and sensitive tables tightly scoped.*

---

## 3. Eventual Runtime-Account Cutover Procedure *(Not Applied in Phase 8.1)*

1. Ensure Migration `004` is applied (`alembic upgrade head`) and `infrastructure/docker/postgres-init-roles.sql` has been executed by the schema owner.
2. Assign a strong random password to `adx_os_app` directly inside PostgreSQL (never store credentials in SQL scripts or Git):
   ```sql
   \password adx_os_app
   ```
3. Verify `adx_os_app` attributes and grants:
   ```sql
   SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls
   FROM pg_roles
   WHERE rolname = 'adx_os_app';
   ```
4. Update runtime environment configuration (`services/api/.env` or production secret manager) so `DATABASE_URL` connects as `adx_os_app`, while retaining the owner/migration credentials separately for `alembic upgrade head`.
5. Run readiness checks, `/api/v1/auth/login`, and `pytest` against a staging database using `adx_os_app` before switching production traffic.
