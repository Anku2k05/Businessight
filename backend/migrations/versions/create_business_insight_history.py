
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b1c2d3e4f5a6"
down_revision: Union[str, Sequence[str], None] = "7c675024ca3d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "business_insight_analyses",

        sa.Column(
            "id",
            sa.Uuid(),
            nullable=False,
        ),

        sa.Column(
            "organization_id",
            sa.Uuid(),
            nullable=False,
        ),

        sa.Column(
            "dataset_id",
            sa.Uuid(),
            nullable=False,
        ),

        sa.Column(
            "cleaned_dataset_id",
            sa.Uuid(),
            nullable=True,
        ),

        sa.Column(
            "created_by_id",
            sa.Uuid(),
            nullable=True,
        ),

        sa.Column(
            "conversation_id",
            sa.Uuid(),
            nullable=False,
        ),

        sa.Column(
            "question",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "selected_version",
            sa.String(length=20),
            nullable=False,
        ),

        sa.Column(
            "summary",
            sa.Text(),
            nullable=False,
        ),

        sa.Column(
            "analysis_data",
            sa.JSON(),
            nullable=False,
        ),

        sa.Column(
            "gemini_explanation",
            sa.Text(),
            nullable=True,
        ),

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

        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),

        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            ondelete="CASCADE",
        ),

        sa.ForeignKeyConstraint(
            ["cleaned_dataset_id"],
            ["cleaned_datasets.id"],
            ondelete="SET NULL",
        ),

        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_business_insight_analyses_organization_id",
        "business_insight_analyses",
        ["organization_id"],
    )

    op.create_index(
        "ix_business_insight_analyses_dataset_id",
        "business_insight_analyses",
        ["dataset_id"],
    )

    op.create_index(
        "ix_business_insight_analyses_conversation_id",
        "business_insight_analyses",
        ["conversation_id"],
    )

    op.create_index(
        "ix_business_insight_analyses_created_at",
        "business_insight_analyses",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_business_insight_analyses_created_at",
        table_name="business_insight_analyses",
    )

    op.drop_index(
        "ix_business_insight_analyses_conversation_id",
        table_name="business_insight_analyses",
    )

    op.drop_index(
        "ix_business_insight_analyses_dataset_id",
        table_name="business_insight_analyses",
    )

    op.drop_index(
        "ix_business_insight_analyses_organization_id",
        table_name="business_insight_analyses",
    )

    op.drop_table("business_insight_analyses")
