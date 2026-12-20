
"""add quality issues to dataset profiles

Revision ID: 47407120574a
Revises: df55a070d806
"""

from alembic import op
import sqlalchemy as sa


revision = "47407120574a"
down_revision = "df55a070d806"
branch_labels = None
depends_on = None


def upgrade():
    # 1. Add the column temporarily allowing NULL
    op.add_column(
        "dataset_profiles",
        sa.Column(
            "quality_issues",
            sa.JSON(),
            nullable=True,
        ),
    )

    # 2. Populate existing records with an empty list
    op.execute(
        "UPDATE dataset_profiles "
        "SET quality_issues = '[]'::json "
        "WHERE quality_issues IS NULL"
    )

    # 3. Make the column mandatory
    op.alter_column(
        "dataset_profiles",
        "quality_issues",
        existing_type=sa.JSON(),
        nullable=False,
    )


def downgrade():
    op.drop_column(
        "dataset_profiles",
        "quality_issues",
    )
