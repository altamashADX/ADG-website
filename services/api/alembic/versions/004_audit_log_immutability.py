"""audit_log_immutability

Enforce append-only protection on audit_logs at the PostgreSQL layer via a
BEFORE UPDATE OR DELETE trigger while leaving migrations 001-003 untouched.

Note: Database triggers and non-superuser runtime privileges provide strong
append-only enforcement against ordinary application operations. A PostgreSQL
superuser can still alter or bypass triggers, which is addressed by separating
the runtime application role (`adx_os_app`) from migration/admin ownership.

Revision ID: 004
Revises: 003
Create Date: 2026-12-11 02:05:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "004"
down_revision: str | Sequence[str] | None = "003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Install append-only immutability trigger on audit_logs."""
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'audit_logs is append-only; % operations are prohibited.', TG_OP
                USING ERRCODE = '42501';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_logs_prevent_mutation
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW
        EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    """Remove append-only immutability trigger from audit_logs."""
    op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_prevent_mutation ON audit_logs;")
    op.execute("DROP FUNCTION IF EXISTS prevent_audit_log_mutation();")
