"""add hashed_password to users

Revision ID: e25d71b3f0a9
Revises: c7b9e0f4a812
Create Date: 2026-05-05 17:26:31.552094

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e25d71b3f0a9"
down_revision: Union[str, None] = "c7b9e0f4a812"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("hashed_password", sa.String(length=128), nullable=False, server_default="")
        )


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("hashed_password")
