"""Lluvia REM en la ventana de 9 a 9 h (para comparar con la lectura de la mañana de los productores).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-02
"""
import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("external_observations", sa.Column("rainfall_9to9_mm", sa.Numeric(8, 2)))
    op.add_column("external_observations", sa.Column("coverage_9to9_hours", sa.Integer))
    op.create_check_constraint("ck_extobs_9to9_nonneg", "external_observations",
                               "rainfall_9to9_mm IS NULL OR rainfall_9to9_mm >= 0")


def downgrade() -> None:
    op.drop_constraint("ck_extobs_9to9_nonneg", "external_observations")
    op.drop_column("external_observations", "coverage_9to9_hours")
    op.drop_column("external_observations", "rainfall_9to9_mm")
