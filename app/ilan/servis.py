"""İlan yaşam döngüsü: durum geçişleri YALNIZCA bu modülden yapılır.

incelemede ──onayla──▶ aktif ──▶ karsilandi | iptal | suresi_doldu
    ├──reddet──▶ reddedildi            (nihai durumlar bir daha değişmez)
    ├──iptal──▶ iptal
    └──süre dolarsa──▶ suresi_doldu
"""
from datetime import timedelta

from sqlalchemy import func, select, update

from ..extensions import db
from ..models import AcilCagri, Bildirim, utcnow
from ..sabitler import GECERLILIK_SAATLERI, MAX_ACIK_ILAN
from ..services import eslesen_gonullulere_bildir, log_yaz

ACIK = ("incelemede", "aktif")

GECISLER = {
    "incelemede": {"aktif", "reddedildi", "iptal", "suresi_doldu"},
    "aktif": {"karsilandi", "iptal", "suresi_doldu"},
    "reddedildi": set(),
    "karsilandi": set(),
    "iptal": set(),
    "suresi_doldu": set(),
}


class IlanHatasi(Exception):
    """Kullanıcıya olduğu gibi gösterilebilecek iş kuralı hatası."""


class GecisHatasi(IlanHatasi):
    pass


def gecis_yap(cagri, yeni, **ek_alanlar):
    """Durumu atomik biçimde değiştirir: yalnızca izinli geçiş ve yalnızca durum hâlâ okunduğumuz gibiyse.

    Aynı anda iki yönetici aynı ilanı onaylamaya çalışırsa yalnızca biri kazanır.
    """
    eski = cagri.durum
    if yeni not in GECISLER.get(eski, set()):
        raise GecisHatasi(f"'{eski}' durumundaki ilan '{yeni}' durumuna geçirilemez.")
    sonuc = db.session.execute(
        update(AcilCagri)
        .where(AcilCagri.cagri_id == cagri.cagri_id, AcilCagri.durum == eski)
        .values(durum=yeni, **ek_alanlar)
    )
    if sonuc.rowcount != 1:
        db.session.refresh(cagri)
        raise GecisHatasi("İlanın durumu bu sırada başka bir işlemle değişti. Sayfayı yenile.")
    db.session.refresh(cagri)
    return cagri


def aktif_ilanlar(simdi=None):
    """Listelerde görünebilen ilanlar: aktif VE süresi dolmamış (süre sonu işi gecikse bile)."""
    simdi = simdi or utcnow()
    return select(AcilCagri).where(AcilCagri.durum == "aktif", AcilCagri.son_gecerlilik > simdi)


def bekleyen_say():
    """Yönetici rozeti: onay bekleyen ve süresi dolmamış ilan sayısı."""
    return db.session.scalar(
        select(func.count()).select_from(AcilCagri)
        .where(AcilCagri.durum == "incelemede", AcilCagri.son_gecerlilik > utcnow())
    )


def _islem(fonksiyon):
    """Başarıda commit, hatada rollback."""
    def sarmal(*args, **kwargs):
        try:
            sonuc = fonksiyon(*args, **kwargs)
            db.session.commit()
            return sonuc
        except Exception:
            db.session.rollback()
            raise
    sarmal.__name__ = fonksiyon.__name__
    sarmal.__doc__ = fonksiyon.__doc__
    return sarmal


@_islem
def ilan_olustur(kullanici, *, sehir, kan_grubu, kurum_adi, iletisim, aciklama, gecerlilik_saat):
    """UC-07: ilan her zaman 'incelemede' başlar."""
    if gecerlilik_saat not in GECERLILIK_SAATLERI:
        raise IlanHatasi("Geçerlilik süresi seçeneklerden biri olmalı.")
    simdi = utcnow()  # süresi dolanlar, süre sonu görevi henüz işaretlememiş olsa da açık sayılmaz
    acik = db.session.scalar(
        select(func.count()).select_from(AcilCagri).where(
            AcilCagri.olusturan_id == kullanici.kullanici_id, AcilCagri.durum.in_(ACIK),
            AcilCagri.son_gecerlilik > simdi,
        )
    )
    if acik >= MAX_ACIK_ILAN:
        raise IlanHatasi(
            f"Aynı anda en fazla {MAX_ACIK_ILAN} açık ilanın olabilir. Önce birini kapat veya sonuçlanmasını bekle."
        )
    kurum_adi = kurum_adi.strip()
    mukerrer = db.session.scalar(
        select(func.count()).select_from(AcilCagri).where(
            AcilCagri.olusturan_id == kullanici.kullanici_id,
            AcilCagri.durum.in_(ACIK),
            AcilCagri.son_gecerlilik > simdi,
            AcilCagri.sehir == sehir,
            AcilCagri.kan_grubu == kan_grubu,
            func.lower(AcilCagri.kurum_adi) == kurum_adi.lower(),
        )
    )
    if mukerrer:
        raise IlanHatasi("Aynı kurum, şehir ve kan grubu için zaten açık bir ilanın var.")
    cagri = AcilCagri(
        olusturan_id=kullanici.kullanici_id, sehir=sehir, kan_grubu=kan_grubu, kurum_adi=kurum_adi,
        iletisim=iletisim.strip(), aciklama=(aciklama or "").strip() or None, durum="incelemede",
        olusturma_tarihi=simdi, son_gecerlilik=simdi + timedelta(hours=gecerlilik_saat),
    )
    db.session.add(cagri)
    return cagri


@_islem
def onayla(cagri, yonetici):
    """UC-08: onay + eşleştirme + günlük tek işlemde. Dönüş: (bildirim sayısı, bildirim alan kullanıcı id'leri)."""
    if cagri.son_gecerlilik <= utcnow():
        gecis_yap(cagri, "suresi_doldu")
        db.session.commit()
        raise IlanHatasi("İlanın geçerlilik süresi dolmuş; onaylanamaz.")
    gecis_yap(cagri, "aktif")
    onceki = db.session.scalar(select(func.coalesce(func.max(Bildirim.bildirim_id), 0)))
    sayi = eslesen_gonullulere_bildir(cagri.cagri_id)
    alicilar = list(db.session.scalars(
        select(Bildirim.kullanici_id).where(Bildirim.cagri_id == cagri.cagri_id, Bildirim.bildirim_id > onceki)
    ))
    log_yaz(yonetici.kullanici_id, "ONAYLA", cagri.cagri_id, f"{sayi} gönüllüye bildirim üretildi")
    return sayi, alicilar


@_islem
def reddet(cagri, yonetici, gerekce):
    """UC-08: red gerekçesi zorunlu."""
    gerekce = (gerekce or "").strip()
    if len(gerekce) < 5:
        raise IlanHatasi("Red gerekçesi en az 5 karakter olmalı.")
    gecis_yap(cagri, "reddedildi", ret_gerekcesi=gerekce)
    log_yaz(yonetici.kullanici_id, "REDDET", cagri.cagri_id, gerekce)
    return cagri


@_islem
def kapat(cagri, kullanici, yeni):
    """UC-09: ilan sahibi 'karsilandi' veya 'iptal'; yönetici başkasının ilanını yalnızca 'iptal' edebilir (günlüğe yazılır)."""
    sahibi = cagri.olusturan_id == kullanici.kullanici_id
    if not sahibi and not kullanici.yonetici_mi:  # yetki, girdi doğrulamasından önce
        raise PermissionError("Bu ilan senin değil.")
    if yeni not in ("karsilandi", "iptal"):
        raise IlanHatasi("Geçersiz işlem.")
    if not sahibi and yeni != "iptal":
        raise PermissionError("Yönetici yalnızca iptal edebilir.")
    gecis_yap(cagri, yeni)
    if kullanici.yonetici_mi and not sahibi:
        log_yaz(kullanici.kullanici_id, "IPTAL_ET", cagri.cagri_id, "Yönetici tarafından iptal edildi")
    return cagri
