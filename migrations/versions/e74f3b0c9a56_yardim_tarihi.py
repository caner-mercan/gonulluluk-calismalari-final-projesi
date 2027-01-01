"""bildirimler.yardim_tarihi: eşleşen gönüllünün "Yardımcı olabilirim" bildirimi (boş = bildirmedi)

Revision ID: e74f3b0c9a56
Revises: d63e2a9b8f45
Create Date: 2027-01-01 13:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "e74f3b0c9a56"
down_revision = "d63e2a9b8f45"
branch_labels = None
depends_on = None


def upgrade():
    # Boş bırakılabilir sütun: iki veritabanında da doğrudan eklenir, tablo yeniden kurulmaz, mevcut satırlar değişmez
    op.add_column("bildirimler", sa.Column("yardim_tarihi", sa.DateTime(), nullable=True))


def downgrade():
    op.execute("ALTER TABLE bildirimler DROP COLUMN yardim_tarihi")
