"""Granizo/helada/viento (D54), cliente del establecimiento (D55) y avisos Web Push (D57)."""
import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade():
    op.add_column("establishments", sa.Column("client_name", sa.String(160)))
    op.create_table(
        "weather_events",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("gauge_id", sa.Uuid, sa.ForeignKey("gauges.id"), nullable=False, index=True),
        sa.Column("observation_date", sa.Date, nullable=False, index=True),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("intensity", sa.String(10), nullable=False),
        sa.Column("comment", sa.Text),
        sa.Column("recorded_by_user_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("gauge_id", "observation_date", "kind", name="uq_event_gauge_day_kind"),
        sa.CheckConstraint("kind IN ('HAIL','FROST','WIND')", name="ck_event_kind"),
        sa.CheckConstraint("intensity IN ('LEVE','MODERADO','FUERTE')", name="ck_event_intensity"),
    )
    op.create_table(
        "push_subscriptions",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("endpoint", sa.Text, nullable=False, unique=True),
        sa.Column("p256dh", sa.String(200), nullable=False),
        sa.Column("auth", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "push_sent",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("gauge_id", sa.Uuid, sa.ForeignKey("gauges.id"), nullable=False, index=True),
        sa.Column("observation_date", sa.Date, nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("detail", sa.JSON),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("gauge_id", "observation_date", "kind", name="uq_push_gauge_day_kind"),
    )


def downgrade():
    op.drop_table("push_sent")
    op.drop_table("push_subscriptions")
    op.drop_table("weather_events")
    op.drop_column("establishments", "client_name")
