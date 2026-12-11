-- ADX OS — Dedicated Read-Only Database Backup Role Provisioning
--
-- Purpose:
--   Provision `adx_os_backup` strictly for encrypted `pg_dump -Fc` logical backups,
--   isolated from schema/migration ownership (`adx_os_user`) and live API runtime
--   DML (`adx_os_app`).
--
-- Security rules:
--   - NO credentials or PASSWORD clauses are stored in this file. Set the role's
--     secret out-of-band (e.g. `\password adx_os_backup` in psql or secret manager).
--   - `adx_os_backup` is strictly NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOINHERIT,
--     NOREPLICATION, and NOBYPASSRLS.
--   - `adx_os_backup` receives read-only SELECT on tables (including alembic_version)
--     and USAGE, SELECT on sequences — zero INSERT, UPDATE, DELETE, TRUNCATE, or DDL.
--   - Run this script connected to the target database as the schema/migration owner
--     (e.g. `adx_os_user`) or a cluster administrator.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'adx_os_backup') THEN
        CREATE ROLE adx_os_backup WITH
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOINHERIT
            NOREPLICATION
            NOBYPASSRLS;
    ELSE
        ALTER ROLE adx_os_backup WITH
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOINHERIT
            NOREPLICATION
            NOBYPASSRLS;
    END IF;
END
$$;

-- Grant database connect and read-only schema usage.
DO $$
BEGIN
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO adx_os_backup', current_database());
END
$$;

GRANT USAGE ON SCHEMA public TO adx_os_backup;

-- Reset and assign read-only grants across all existing tables and sequences.
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM adx_os_backup;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM adx_os_backup;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO adx_os_backup;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO adx_os_backup;

-- Ensure future tables and sequences created by the current migration/owner role
-- automatically receive read-only grants for backups.
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO adx_os_backup;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO adx_os_backup;

-- If executed by a superuser or member of `adx_os_user`, also cover objects
-- created later by `adx_os_user`.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'adx_os_user')
       AND current_user <> 'adx_os_user'
       AND pg_has_role(current_user, 'adx_os_user', 'MEMBER') THEN
        EXECUTE 'ALTER DEFAULT PRIVILEGES FOR ROLE adx_os_user IN SCHEMA public GRANT SELECT ON TABLES TO adx_os_backup';
        EXECUTE 'ALTER DEFAULT PRIVILEGES FOR ROLE adx_os_user IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO adx_os_backup';
    END IF;
END
$$;
