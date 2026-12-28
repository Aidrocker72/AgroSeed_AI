"""Allow commodity codes such as OIL_USD."""
from alembic import op

revision = "005_rate_codes"
down_revision = "004_add_exchange_rates"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE exchange_rates ALTER COLUMN currency TYPE VARCHAR(16)")


def downgrade():
    # PostgreSQL rejects the downgrade if longer codes are still in use.
    op.execute("ALTER TABLE exchange_rates ALTER COLUMN currency TYPE VARCHAR(3)")
