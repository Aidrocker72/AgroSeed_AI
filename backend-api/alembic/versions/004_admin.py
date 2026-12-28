"""Owner accounts, company access controls and access history."""
from alembic import op
import sqlalchemy as sa

revision = "004_admin"
down_revision = "003_offers"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("is_admin", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("users", sa.Column("admin_session", sa.String(64)))
    op.add_column("companies", sa.Column("suspended", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("companies", sa.Column("access_version", sa.Integer, nullable=False, server_default="0"))
    op.create_table(
        "access_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("actor_id", sa.Integer, sa.ForeignKey("users.id")),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("days", sa.Integer),
        sa.Column("previous_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("access_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("access_events")
    op.drop_column("companies", "access_version")
    op.drop_column("companies", "suspended")
    op.drop_column("users", "admin_session")
    op.drop_column("users", "is_admin")
