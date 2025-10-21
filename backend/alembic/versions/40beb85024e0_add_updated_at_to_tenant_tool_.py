"""add_updated_at_to_tenant_tool_permissions

Revision ID: 40beb85024e0
Revises: 001_init_base_schema
Create Date: 2025-10-20 21:52:27.134293

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '40beb85024e0'
down_revision: Union[str, None] = '001_init_base_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add updated_at column to tenant_tool_permissions table
    op.add_column('tenant_tool_permissions',
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False)
    )


def downgrade() -> None:
    # Remove updated_at column from tenant_tool_permissions table
    op.drop_column('tenant_tool_permissions', 'updated_at')
