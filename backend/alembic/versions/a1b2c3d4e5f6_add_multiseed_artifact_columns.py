"""add_multiseed_artifact_columns

Revision ID: a1b2c3d4e5f6
Revises: 73a615f2fc33
Create Date: 2026-12-21 03:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "73a615f2fc33"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add nullable per-seed artifact and training seed columns safely."""
    op.add_column("algorithm_runs", sa.Column("seed_artifacts", sa.JSON(), nullable=True))
    op.add_column("training_history", sa.Column("seed", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_training_history_seed"), "training_history", ["seed"], unique=False)


def downgrade() -> None:
    """Remove nullable per-seed columns."""
    op.drop_index(op.f("ix_training_history_seed"), table_name="training_history")
    op.drop_column("training_history", "seed")
    op.drop_column("algorithm_runs", "seed_artifacts")
