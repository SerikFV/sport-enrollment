"""Introduce a role catalog for the existing supported roles."""

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().dialect.name == "sqlite":
        return
    roles = op.create_table("roles", sa.Column("name", sa.String(16), primary_key=True))
    op.bulk_insert(roles, [{"name": name} for name in ("student", "admin", "coach")])
    op.create_foreign_key("fk_users_role_roles", "users", "roles", ["role"], ["name"])


def downgrade():
    if op.get_context().dialect.name == "sqlite":
        return
    op.drop_constraint("fk_users_role_roles", "users", type_="foreignkey")
    op.drop_table("roles")
