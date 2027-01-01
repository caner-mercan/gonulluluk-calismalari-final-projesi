"""5 tablo: kandostum_schema.sql ile birebir. SQLite ve PostgreSQL'de aynı şemayı üretir."""
import hashlib

import sqlalchemy as sa
from sqlalchemy import event

from .db_triggers import create_statements
from .extensions import db
from .sabitler import BILDIRIM_KANALLARI, CAGRI_DURUMLARI, ISLEM_TURLERI, KAN_GRUPLARI, ROLLER
from .security import hash_password, verify_password


from .zaman import utcnow  # noqa: E402,F401  (veritabanında tüm zamanlar UTC ve saat dilimsiz saklanır)


def _in(sutun, degerler):
    return f"{sutun} IN ({', '.join(repr(d) for d in degerler)})"


class Kullanici(db.Model):
    __tablename__ = "kullanicilar"
    __table_args__ = (
        sa.CheckConstraint(_in("kan_grubu", KAN_GRUPLARI), name="kan_grubu"),
        sa.CheckConstraint(_in("rol", ROLLER), name="rol"),
        sa.Index("idx_kullanici_eslestirme", "sehir", "kan_grubu"),
        {"sqlite_autoincrement": True},
    )

    kullanici_id = db.Column(db.Integer, primary_key=True)
    ad_soyad = db.Column(db.String(100), nullable=False)
    eposta = db.Column(db.String(150), nullable=False, unique=True)
    sifre_hash = db.Column(db.String(255), nullable=False)
    telefon = db.Column(db.String(20))
    sehir = db.Column(db.String(60), nullable=False)
    kan_grubu = db.Column(db.String(5), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="gonullu", server_default="gonullu")
    bildirim_izni = db.Column(
        db.Boolean(create_constraint=True, name="bildirim_izni"),
        nullable=False, default=False, server_default=sa.false(),
    )
    kvkk_onay_tarihi = db.Column(db.DateTime, nullable=False)
    aktif_mi = db.Column(
        db.Boolean(create_constraint=True, name="aktif_mi"),
        nullable=False, default=True, server_default=sa.true(),
    )
    kayit_tarihi = db.Column(
        db.DateTime, nullable=False, default=utcnow, server_default=sa.func.now()
    )
    eposta_izni = db.Column(  # eşleşen ilanlar için ayrıca e-posta (ayrı açık rıza)
        db.Boolean(create_constraint=True, name="eposta_izni"),
        nullable=False, default=False, server_default=sa.false(),
    )

    bildirimler = db.relationship(
        "Bildirim", back_populates="kullanici", cascade="all, delete-orphan", passive_deletes=True
    )
    bagislar = db.relationship(
        "BagisKaydi", back_populates="kullanici", cascade="all, delete-orphan", passive_deletes=True
    )

    def set_password(self, parola):
        self.sifre_hash = hash_password(parola)

    def check_password(self, parola):
        return verify_password(self.sifre_hash, parola)

    def parola_izi(self):
        """Parola değişince değişen kısa iz: eski oturumları ve sıfırlama bağlantılarını geçersiz kılar."""
        return hashlib.sha256(self.sifre_hash.encode("utf-8")).hexdigest()[:16]

    @property
    def yonetici_mi(self):
        return self.rol == "yonetici"

    def __repr__(self):
        return f"<Kullanici {self.kullanici_id} {self.rol}>"


class AcilCagri(db.Model):
    __tablename__ = "acil_cagrilar"
    __table_args__ = (
        sa.CheckConstraint(_in("kan_grubu", KAN_GRUPLARI), name="kan_grubu"),
        sa.CheckConstraint(_in("durum", CAGRI_DURUMLARI), name="durum"),
        sa.CheckConstraint("son_gecerlilik > olusturma_tarihi", name="gecerlilik_sirasi"),
        sa.Index("idx_cagri_eslestirme", "durum", "sehir", "kan_grubu"),
        sa.Index("idx_cagri_sure", "durum", "son_gecerlilik"),
        {"sqlite_autoincrement": True},
    )

    cagri_id = db.Column(db.Integer, primary_key=True)
    olusturan_id = db.Column(
        db.Integer, db.ForeignKey("kullanicilar.kullanici_id", ondelete="SET NULL")
    )
    sehir = db.Column(db.String(60), nullable=False)
    kan_grubu = db.Column(db.String(5), nullable=False)
    kurum_adi = db.Column(db.String(150), nullable=False)
    iletisim = db.Column(db.String(100), nullable=False)
    aciklama = db.Column(db.Text)
    durum = db.Column(db.String(20), nullable=False, default="incelemede", server_default="incelemede")
    ret_gerekcesi = db.Column(db.Text)
    olusturma_tarihi = db.Column(
        db.DateTime, nullable=False, default=utcnow, server_default=sa.func.now()
    )
    son_gecerlilik = db.Column(db.DateTime, nullable=False)

    olusturan = db.relationship("Kullanici", passive_deletes=True)
    bildirimler = db.relationship(
        "Bildirim", back_populates="cagri", cascade="all, delete-orphan", passive_deletes=True
    )

    # İlan sahibinin incelemedeyken değiştirebildiği alanlar
    DUZENLENEBILIR = ("sehir", "kan_grubu", "kurum_adi", "iletisim", "aciklama", "son_gecerlilik")

    def icerik_izi(self):
        """İçerik değişince değişen kısa iz: yönetici yalnızca ekranda gördüğü içeriği onaylayabilir."""
        return hashlib.sha256(repr([getattr(self, a) for a in self.DUZENLENEBILIR]).encode("utf-8")).hexdigest()[:16]

    @property
    def gorunen_durum(self):
        """Süre sonu görevi gecikse bile süresi geçen açık ilan 'süresi doldu' görünür."""
        return "suresi_doldu" if self.durum in ("incelemede", "aktif") and self.son_gecerlilik <= utcnow() else self.durum

    @property
    def duzenlenebilir_mi(self):
        return self.gorunen_durum == "incelemede"


class Bildirim(db.Model):
    __tablename__ = "bildirimler"
    __table_args__ = (
        sa.UniqueConstraint("kullanici_id", "cagri_id"),
        sa.CheckConstraint(_in("kanal", BILDIRIM_KANALLARI), name="kanal"),
        {"sqlite_autoincrement": True},
    )

    bildirim_id = db.Column(db.Integer, primary_key=True)
    kullanici_id = db.Column(
        db.Integer, db.ForeignKey("kullanicilar.kullanici_id", ondelete="CASCADE"), nullable=False
    )
    cagri_id = db.Column(
        db.Integer, db.ForeignKey("acil_cagrilar.cagri_id", ondelete="CASCADE"), nullable=False
    )
    gonderim_tarihi = db.Column(
        db.DateTime, nullable=False, default=utcnow, server_default=sa.func.now()
    )
    okundu = db.Column(
        db.Boolean(create_constraint=True, name="okundu"),
        nullable=False, default=False, server_default=sa.false(),
    )
    kanal = db.Column(db.String(10), nullable=False, default="APP", server_default="APP")
    yardim_tarihi = db.Column(db.DateTime)  # "Yardımcı olabilirim" dediği an; boş = bildirmedi veya geri çekti

    kullanici = db.relationship("Kullanici", back_populates="bildirimler")
    cagri = db.relationship("AcilCagri", back_populates="bildirimler")


class BagisKaydi(db.Model):
    __tablename__ = "bagis_kayitlari"
    __table_args__ = (
        sa.Index("idx_bagis_kullanici", "kullanici_id", sa.text("bagis_tarihi DESC")),
        {"sqlite_autoincrement": True},
    )

    bagis_id = db.Column(db.Integer, primary_key=True)
    kullanici_id = db.Column(
        db.Integer, db.ForeignKey("kullanicilar.kullanici_id", ondelete="CASCADE"), nullable=False
    )
    bagis_tarihi = db.Column(db.Date, nullable=False)
    bagis_noktasi = db.Column(db.String(150))
    aciklama_notu = db.Column(db.String(255))
    eklenme_tarihi = db.Column(
        db.DateTime, nullable=False, default=utcnow, server_default=sa.func.now()
    )

    kullanici = db.relationship("Kullanici", back_populates="bagislar")


class YoneticiLog(db.Model):
    """Salt-ekleme günlüğü: güncelleme ve silme veritabanı tetikleyicileriyle engellenir."""

    __tablename__ = "yonetici_log"
    __table_args__ = (
        sa.CheckConstraint(_in("islem_turu", ISLEM_TURLERI), name="islem_turu"),
        {"sqlite_autoincrement": True},
    )

    log_id = db.Column(db.Integer, primary_key=True)
    yonetici_id = db.Column(
        db.Integer, db.ForeignKey("kullanicilar.kullanici_id", ondelete="RESTRICT"), nullable=False
    )
    hedef_cagri_id = db.Column(
        db.Integer, db.ForeignKey("acil_cagrilar.cagri_id", ondelete="SET NULL")
    )
    islem_turu = db.Column(db.String(30), nullable=False)
    islem_detayi = db.Column(db.Text)
    islem_tarihi = db.Column(
        db.DateTime, nullable=False, default=utcnow, server_default=sa.func.now()
    )


class GirisDenemesi(db.Model):
    """Başarısız giriş / parola doğrulama denemeleri (kaba kuvvet sınırı). Kişisel veri tutmaz:
    anahtar e-postanın SHA-256 özeti veya IP adresidir; eski kayıtlar düzenli silinir."""

    __tablename__ = "giris_denemeleri"
    __table_args__ = (
        sa.Index("idx_giris_anahtar_zaman", "anahtar", "zaman"),
        {"sqlite_autoincrement": True},
    )

    deneme_id = db.Column(db.Integer, primary_key=True)
    anahtar = db.Column(db.String(80), nullable=False)
    zaman = db.Column(db.DateTime, nullable=False, default=utcnow, server_default=sa.func.now())


@event.listens_for(YoneticiLog.__table__, "after_create")
def _tetikleyicileri_kur(target, connection, **kw):
    for ifade in create_statements(connection.dialect.name):
        connection.exec_driver_sql(ifade)
