"""ilk sema: 5 tablo

Revision ID: c8e2d556f11e
Revises: 
Create Date: 2026-12-16 14:50:09.464065

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c8e2d556f11e'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('kullanicilar',
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('ad_soyad', sa.String(length=100), nullable=False),
    sa.Column('eposta', sa.String(length=150), nullable=False),
    sa.Column('sifre_hash', sa.String(length=255), nullable=False),
    sa.Column('telefon', sa.String(length=20), nullable=True),
    sa.Column('sehir', sa.String(length=60), nullable=False),
    sa.Column('kan_grubu', sa.String(length=5), nullable=False),
    sa.Column('rol', sa.String(length=20), server_default='gonullu', nullable=False),
    sa.Column('bildirim_izni', sa.Boolean(create_constraint=True, name='bildirim_izni'), server_default=sa.false(), nullable=False),
    sa.Column('kvkk_onay_tarihi', sa.DateTime(), nullable=False),
    sa.Column('aktif_mi', sa.Boolean(create_constraint=True, name='aktif_mi'), server_default=sa.true(), nullable=False),
    sa.Column('kayit_tarihi', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.CheckConstraint("kan_grubu IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', '0+', '0-')", name=op.f('ck_kullanicilar_kan_grubu')),
    sa.CheckConstraint("rol IN ('gonullu', 'talep_sahibi', 'yonetici')", name=op.f('ck_kullanicilar_rol')),
    sa.PrimaryKeyConstraint('kullanici_id', name=op.f('pk_kullanicilar')),
    sa.UniqueConstraint('eposta', name=op.f('uq_kullanicilar_eposta')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('kullanicilar', schema=None) as batch_op:
        batch_op.create_index('idx_kullanici_eslestirme', ['sehir', 'kan_grubu'], unique=False)

    op.create_table('acil_cagrilar',
    sa.Column('cagri_id', sa.Integer(), nullable=False),
    sa.Column('olusturan_id', sa.Integer(), nullable=True),
    sa.Column('sehir', sa.String(length=60), nullable=False),
    sa.Column('kan_grubu', sa.String(length=5), nullable=False),
    sa.Column('kurum_adi', sa.String(length=150), nullable=False),
    sa.Column('iletisim', sa.String(length=100), nullable=False),
    sa.Column('aciklama', sa.Text(), nullable=True),
    sa.Column('durum', sa.String(length=20), server_default='incelemede', nullable=False),
    sa.Column('ret_gerekcesi', sa.Text(), nullable=True),
    sa.Column('olusturma_tarihi', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('son_gecerlilik', sa.DateTime(), nullable=False),
    sa.CheckConstraint("durum IN ('incelemede', 'aktif', 'karsilandi', 'iptal', 'reddedildi', 'suresi_doldu')", name=op.f('ck_acil_cagrilar_durum')),
    sa.CheckConstraint("kan_grubu IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', '0+', '0-')", name=op.f('ck_acil_cagrilar_kan_grubu')),
    sa.CheckConstraint('son_gecerlilik > olusturma_tarihi', name=op.f('ck_acil_cagrilar_gecerlilik_sirasi')),
    sa.ForeignKeyConstraint(['olusturan_id'], ['kullanicilar.kullanici_id'], name=op.f('fk_acil_cagrilar_olusturan_id_kullanicilar'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('cagri_id', name=op.f('pk_acil_cagrilar')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('acil_cagrilar', schema=None) as batch_op:
        batch_op.create_index('idx_cagri_eslestirme', ['durum', 'sehir', 'kan_grubu'], unique=False)
        batch_op.create_index('idx_cagri_sure', ['durum', 'son_gecerlilik'], unique=False)

    op.create_table('bagis_kayitlari',
    sa.Column('bagis_id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('bagis_tarihi', sa.Date(), nullable=False),
    sa.Column('bagis_noktasi', sa.String(length=150), nullable=True),
    sa.Column('aciklama_notu', sa.String(length=255), nullable=True),
    sa.Column('eklenme_tarihi', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.kullanici_id'], name=op.f('fk_bagis_kayitlari_kullanici_id_kullanicilar'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('bagis_id', name=op.f('pk_bagis_kayitlari')),
    sqlite_autoincrement=True
    )
    # İfade tabanlı indeks (DESC) otomatik üretilmez; elle eklenir.
    op.create_index('idx_bagis_kullanici', 'bagis_kayitlari', ['kullanici_id', sa.text('bagis_tarihi DESC')])
    op.create_table('bildirimler',
    sa.Column('bildirim_id', sa.Integer(), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('cagri_id', sa.Integer(), nullable=False),
    sa.Column('gonderim_tarihi', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('okundu', sa.Boolean(create_constraint=True, name='okundu'), server_default=sa.false(), nullable=False),
    sa.Column('kanal', sa.String(length=10), server_default='APP', nullable=False),
    sa.CheckConstraint("kanal IN ('APP', 'EMAIL')", name=op.f('ck_bildirimler_kanal')),
    sa.ForeignKeyConstraint(['cagri_id'], ['acil_cagrilar.cagri_id'], name=op.f('fk_bildirimler_cagri_id_acil_cagrilar'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.kullanici_id'], name=op.f('fk_bildirimler_kullanici_id_kullanicilar'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('bildirim_id', name=op.f('pk_bildirimler')),
    sa.UniqueConstraint('kullanici_id', 'cagri_id', name=op.f('uq_bildirimler_kullanici_id')),
    sqlite_autoincrement=True
    )
    op.create_table('yonetici_log',
    sa.Column('log_id', sa.Integer(), nullable=False),
    sa.Column('yonetici_id', sa.Integer(), nullable=False),
    sa.Column('hedef_cagri_id', sa.Integer(), nullable=True),
    sa.Column('islem_turu', sa.String(length=30), nullable=False),
    sa.Column('islem_detayi', sa.Text(), nullable=True),
    sa.Column('islem_tarihi', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.CheckConstraint("islem_turu IN ('ONAYLA', 'REDDET', 'IPTAL_ET', 'SIL', 'ESLESTIR')", name=op.f('ck_yonetici_log_islem_turu')),
    sa.ForeignKeyConstraint(['hedef_cagri_id'], ['acil_cagrilar.cagri_id'], name=op.f('fk_yonetici_log_hedef_cagri_id_acil_cagrilar'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['yonetici_id'], ['kullanicilar.kullanici_id'], name=op.f('fk_yonetici_log_yonetici_id_kullanicilar'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('log_id', name=op.f('pk_yonetici_log')),
    sqlite_autoincrement=True
    )


def downgrade():
    op.drop_table('yonetici_log')
    op.drop_table('bildirimler')
    op.drop_index('idx_bagis_kullanici', table_name='bagis_kayitlari')
    op.drop_table('bagis_kayitlari')
    with op.batch_alter_table('acil_cagrilar', schema=None) as batch_op:
        batch_op.drop_index('idx_cagri_sure')
        batch_op.drop_index('idx_cagri_eslestirme')

    op.drop_table('acil_cagrilar')
    with op.batch_alter_table('kullanicilar', schema=None) as batch_op:
        batch_op.drop_index('idx_kullanici_eslestirme')

    op.drop_table('kullanicilar')
