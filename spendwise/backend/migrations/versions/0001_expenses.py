"""Create expense persistence schema."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_expenses"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the expense table, integrity constraints, and lookup indexes."""
    op.create_table(
        "expenses",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("merchant", sa.String(length=255), nullable=True),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("amount_minor > 0", name="ck_expenses_amount_positive"),
        sa.CheckConstraint(
            "btrim(description) <> ''", name="ck_expenses_description_nonempty"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("expense_date", "category", "merchant", "created_at"):
        op.create_index(f"ix_expenses_{column}", "expenses", [column])
    op.execute(
        """
        CREATE FUNCTION spendwise_set_updated_at() RETURNS trigger AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        "CREATE TRIGGER expenses_updated_at BEFORE UPDATE ON expenses "
        "FOR EACH ROW EXECUTE FUNCTION spendwise_set_updated_at()"
    )


def downgrade() -> None:
    """Remove the indexes and expense table created by this migration."""
    op.execute("DROP TRIGGER expenses_updated_at ON expenses")
    op.execute("DROP FUNCTION spendwise_set_updated_at()")
    for column in ("expense_date", "category", "merchant", "created_at"):
        op.drop_index(f"ix_expenses_{column}", table_name="expenses")
    op.drop_table("expenses")
