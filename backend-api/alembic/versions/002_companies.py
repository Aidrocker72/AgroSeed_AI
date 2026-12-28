"""One private company per existing account."""
from alembic import op

revision = "002_companies"
down_revision = "001_initial_migration"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE companies (
            id SERIAL PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            access_until TIMESTAMPTZ NOT NULL,
            is_trial BOOLEAN NOT NULL
        )
    """)
    op.execute("""
        INSERT INTO companies (id, name, access_until, is_trial)
        SELECT id, 'Компания ' || id, NOW() + INTERVAL '14 days', TRUE FROM users
    """)
    op.execute("""
        SELECT setval(pg_get_serial_sequence('companies', 'id'),
                      COALESCE(MAX(id), 0) + 1, FALSE) FROM companies
    """)
    op.execute("ALTER TABLE users ADD COLUMN company_id INTEGER REFERENCES companies(id)")
    op.execute("UPDATE users SET company_id = id")
    op.execute("ALTER TABLE users ALTER COLUMN company_id SET NOT NULL")
    op.create_index("ix_users_company_id", "users", ["company_id"])


def downgrade():
    op.drop_column("users", "company_id")
    op.drop_table("companies")
