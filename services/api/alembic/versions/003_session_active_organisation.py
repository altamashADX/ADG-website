"""session_active_organisation

Revision ID: 003
Revises: 002
Create Date: 2026-12-10 23:54:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '003'
down_revision: Union[str, Sequence[str], None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add session-scoped active_organisation_id to user_sessions."""
    op.add_column(
        'user_sessions',
        sa.Column('active_organisation_id', sa.UUID(), nullable=True),
    )
    op.create_index(
        'ix_user_sessions_active_organisation_id',
        'user_sessions',
        ['active_organisation_id'],
        unique=False,
    )
    op.create_foreign_key(
        op.f('fk_user_sessions_active_organisation_id_organisations'),
        'user_sessions',
        'organisations',
        ['active_organisation_id'],
        ['id'],
        ondelete='SET NULL',
    )


def downgrade() -> None:
    """Remove session-scoped active_organisation_id from user_sessions."""
    op.drop_constraint(
        op.f('fk_user_sessions_active_organisation_id_organisations'),
        'user_sessions',
        type_='foreignkey',
    )
    op.drop_index(
        'ix_user_sessions_active_organisation_id',
        table_name='user_sessions',
    )
    op.drop_column('user_sessions', 'active_organisation_id')
