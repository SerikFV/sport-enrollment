"""Store authentication limits across application workers."""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "auth_attempts", sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("resets_at", sa.DateTime(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
    )
    op.create_index("ix_auth_attempts_resets_at", "auth_attempts", ["resets_at"])


def downgrade():
    op.drop_table("auth_attempts")
