"""Mapa de aportes: administrador, consentimiento y visibilidad compartida por defecto.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-01
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE users ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT false")
    op.execute("ALTER TABLE users ADD COLUMN share_consent_at TIMESTAMPTZ")
    op.execute("ALTER TABLE gauges ADD CONSTRAINT ck_gauges_visibility CHECK (visibility IN ('PRIVATE','SHARED','PUBLIC_APPROX'))")
    op.execute("CREATE INDEX ix_gauges_public ON gauges (visibility, status)")
    # Los pluviómetros existentes conservan su visibilidad: no se publica nada sin consentimiento.


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_gauges_public")
    op.execute("ALTER TABLE gauges DROP CONSTRAINT IF EXISTS ck_gauges_visibility")
    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS share_consent_at")
    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS is_admin")
