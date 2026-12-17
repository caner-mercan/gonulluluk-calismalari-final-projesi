"""giris_denemeleri: kaba kuvvet (başarısız giriş) sınırı için sayaç tablosu

Revision ID: b52d1f8a7c34
Revises: a41b7c90d2e3
Create Date: 2026-12-17 18:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "b52d1f8a7c34"
down_revision = "a41b7c90d2e3"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "giris_denemeleri",
        sa.Column("deneme_id", sa.Integer(), nullable=False),
        sa.Column("anahtar", sa.String(length=80), nullable=False),
        sa.Column("zaman", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("deneme_id", name=op.f("pk_giris_denemeleri")),
        sqlite_autoincrement=True,
    )
    op.create_index("idx_giris_anahtar_zaman", "giris_denemeleri", ["anahtar", "zaman"])


def downgrade():
    op.drop_index("idx_giris_anahtar_zaman", table_name="giris_denemeleri")
    op.drop_table("giris_denemeleri")
