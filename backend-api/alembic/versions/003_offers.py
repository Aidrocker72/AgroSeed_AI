"""Supplier quotes are isolated from the ETL database."""
from alembic import op
import sqlalchemy as sa

revision = "003_offers"
down_revision = "002_companies"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "offers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("company_id", sa.Integer, sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("supplier", sa.String(120), nullable=False),
        sa.Column("product", sa.String(160), nullable=False),
        sa.Column("offered_on", sa.Date, nullable=False),
        sa.Column("weight_kg", sa.Numeric(10, 3), nullable=False),
        sa.Column("price_rub", sa.Numeric(12, 2), nullable=False),
    )


def downgrade():
    op.drop_table("offers")
