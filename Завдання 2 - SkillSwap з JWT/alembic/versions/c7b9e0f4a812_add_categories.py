"""add categories table and link skills

Revision ID: c7b9e0f4a812
Revises: 8a4e6d21c5f3
Create Date: 2026-04-29 20:41:57.118630

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c7b9e0f4a812"
down_revision: Union[str, None] = "8a4e6d21c5f3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    with op.batch_alter_table("skills", schema=None) as batch_op:
        batch_op.add_column(sa.Column("category_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_skills_category_id_categories", "categories", ["category_id"], ["id"], ondelete="SET NULL"
        )


def downgrade() -> None:
    with op.batch_alter_table("skills", schema=None) as batch_op:
        batch_op.drop_constraint("fk_skills_category_id_categories", type_="foreignkey")
        batch_op.drop_column("category_id")
    op.drop_table("categories")
