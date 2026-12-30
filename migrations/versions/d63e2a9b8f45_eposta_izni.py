"""kullanicilar.eposta_izni: eşleşen ilanlar için e-posta bildirimi izni (varsayılan kapalı)

Revision ID: d63e2a9b8f45
Revises: b52d1f8a7c34
Create Date: 2026-12-30 15:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "d63e2a9b8f45"
down_revision = "b52d1f8a7c34"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == "sqlite":
        # batch modu tabloyu silip yeniden kurar ve FK CASCADE ile bağlı kayıtları silebilirdi; doğrudan ekle
        op.execute(
            "ALTER TABLE kullanicilar ADD COLUMN eposta_izni BOOLEAN DEFAULT 0 NOT NULL "
            "CONSTRAINT ck_kullanicilar_eposta_izni CHECK (eposta_izni IN (0, 1))"
        )
    else:
        op.add_column("kullanicilar", sa.Column("eposta_izni", sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade():
    op.execute("ALTER TABLE kullanicilar DROP COLUMN eposta_izni")
