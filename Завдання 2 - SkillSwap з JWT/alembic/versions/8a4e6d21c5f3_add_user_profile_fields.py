"""add avatar_url, phone, location to users

Revision ID: 8a4e6d21c5f3
Revises: 3f1c2a9b7d10
Create Date: 2026-04-27 19:03:12.904417

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8a4e6d21c5f3"
down_revision: Union[str, None] = "3f1c2a9b7d10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("avatar_url", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("phone", sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column("location", sa.String(length=100), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("location")
        batch_op.drop_column("phone")
        batch_op.drop_column("avatar_url")
