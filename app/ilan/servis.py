"""İlan yaşam döngüsü: durum geçişleri YALNIZCA bu modülden yapılır.

incelemede ──onayla──▶ aktif ──▶ karsilandi | iptal | suresi_doldu
    ├──reddet──▶ reddedildi            (nihai durumlar bir daha değişmez)
    ├──iptal──▶ iptal
    └──süre dolarsa──▶ suresi_doldu
"""
from datetime import timedelta

from sqlalchemy import func, select, update

from ..extensions import db
from ..models import AcilCagri, Bildirim, Kullanici, utcnow
from ..sabitler import GECERLILIK_SAATLERI, MAX_ACIK_ILAN
from ..services import eslesen_gonullulere_bildir, log_yaz

ACIK = ("incelemede", "aktif")
DUZENLENEMEZ = "Bu ilan artık incelemede değil; düzenlenemez. Bilgi yanlışsa ilanı iptal edip yenisini açabilirsin."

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


def gecis_yap(cagri, yeni, kosullar=(), **ek_alanlar):
    """Durumu atomik biçimde değiştirir: yalnızca izinli geçiş ve yalnızca durum hâlâ okunduğumuz gibiyse.

    Aynı anda iki yönetici aynı ilanı onaylamaya çalışırsa yalnızca biri kazanır.
    """
    eski = cagri.durum
    if yeni not in GECISLER.get(eski, set()):
        raise GecisHatasi(f"'{eski}' durumundaki ilan '{yeni}' durumuna geçirilemez.")
    sonuc = db.session.execute(
        update(AcilCagri)
        .where(AcilCagri.cagri_id == cagri.cagri_id, AcilCagri.durum == eski, *kosullar)
        .values(durum=yeni, **ek_alanlar)
    )
    if sonuc.rowcount != 1:
        db.session.refresh(cagri)
        raise GecisHatasi("İlan bu sırada başka bir işlemle değişti. Sayfayı yenile.")
    db.session.refresh(cagri)
    return cagri


def aktif_ilanlar(simdi=None):
    """Listelerde görünebilen ilanlar: aktif VE süresi dolmamış (süre sonu işi gecikse bile)."""
    simdi = simdi or utcnow()
    return select(AcilCagri).where(AcilCagri.durum == "aktif", AcilCagri.son_gecerlilik > simdi)


def bekleyen_say(bitis_siniri=None):
    """Onay bekleyen ve süresi dolmamış ilan sayısı. bitis_siniri verilirse yalnızca süresi o ana kadar dolacaklar."""
    sorgu = select(func.count()).select_from(AcilCagri).where(
        AcilCagri.durum == "incelemede", AcilCagri.son_gecerlilik > utcnow())
    if bitis_siniri is not None:
        sorgu = sorgu.where(AcilCagri.son_gecerlilik <= bitis_siniri)
    return db.session.scalar(sorgu)


def yardim_sayilari(cagri_idler):
    """İlan başına "Yardımcı olabilirim" diyen üye sayısı: {cagri_id: sayı}. Yalnızca sayı döner, kimlik dönmez."""
    return dict(db.session.execute(
        select(Bildirim.cagri_id, func.count())
        .join(Kullanici, Kullanici.kullanici_id == Bildirim.kullanici_id)
        .where(Bildirim.cagri_id.in_(cagri_idler), Bildirim.yardim_tarihi.is_not(None), Kullanici.aktif_mi.is_(True))
        .group_by(Bildirim.cagri_id)
    ).all())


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


def _mukerrer_denetle(kullanici, sehir, kan_grubu, kurum_adi, simdi, haric_id=None):
    sorgu = select(func.count()).select_from(AcilCagri).where(
        AcilCagri.olusturan_id == kullanici.kullanici_id,
        AcilCagri.durum.in_(ACIK),
        AcilCagri.son_gecerlilik > simdi,
        AcilCagri.sehir == sehir,
        AcilCagri.kan_grubu == kan_grubu,
        func.lower(AcilCagri.kurum_adi) == kurum_adi.lower(),
    )
    if haric_id is not None:
        sorgu = sorgu.where(AcilCagri.cagri_id != haric_id)
    if db.session.scalar(sorgu):
        raise IlanHatasi("Aynı kurum, şehir ve kan grubu için zaten açık bir ilanın var.")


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
    _mukerrer_denetle(kullanici, sehir, kan_grubu, kurum_adi, simdi)
    cagri = AcilCagri(
        olusturan_id=kullanici.kullanici_id, sehir=sehir, kan_grubu=kan_grubu, kurum_adi=kurum_adi,
        iletisim=iletisim.strip(), aciklama=(aciklama or "").strip() or None, durum="incelemede",
        olusturma_tarihi=simdi, son_gecerlilik=simdi + timedelta(hours=gecerlilik_saat),
    )
    db.session.add(cagri)
    return cagri


@_islem
def duzenle(cagri, kullanici, *, sehir, kan_grubu, kurum_adi, iletisim, aciklama, gecerlilik_saat):
    """İlan sahibi, onay bekleyen ilanını düzeltir. Durum değişmez; yayındaki ilan düzenlenemez (onaysız içerik yayınlanmasın).

    Süre her zaman ilk gönderim anından sayılır: düzenleyerek 72 saat sınırı uzatılamaz.
    """
    if cagri.olusturan_id != kullanici.kullanici_id:
        raise PermissionError("Bu ilan senin değil.")
    if gecerlilik_saat not in GECERLILIK_SAATLERI:
        raise IlanHatasi("Geçerlilik süresi seçeneklerden biri olmalı.")
    simdi = utcnow()
    son_gecerlilik = cagri.olusturma_tarihi + timedelta(hours=gecerlilik_saat)
    if son_gecerlilik <= simdi:
        raise IlanHatasi("Seçtiğin süre, ilanı ilk gönderdiğin andan sayıldığında çoktan dolmuş. Daha uzun bir süre seç.")
    kurum_adi = kurum_adi.strip()
    _mukerrer_denetle(kullanici, sehir, kan_grubu, kurum_adi, simdi, haric_id=cagri.cagri_id)
    # Koşullu UPDATE: yönetici bu sırada onayladıysa/reddettiyse düzenleme uygulanmaz
    sonuc = db.session.execute(
        update(AcilCagri)
        .where(AcilCagri.cagri_id == cagri.cagri_id, AcilCagri.durum == "incelemede", AcilCagri.son_gecerlilik > simdi)
        .values(sehir=sehir, kan_grubu=kan_grubu, kurum_adi=kurum_adi, iletisim=iletisim.strip(),
                aciklama=(aciklama or "").strip() or None, son_gecerlilik=son_gecerlilik)
    )
    if sonuc.rowcount != 1:
        raise GecisHatasi(DUZENLENEMEZ)
    db.session.refresh(cagri)
    return cagri


def _gorulen_icerik(cagri, iz):
    """Yöneticinin gördüğü içerik hâlâ aynı mı? Dönüş: geçiş UPDATE'ine eklenecek koşullar (araya giren düzenlemeye karşı)."""
    if iz != cagri.icerik_izi():
        raise IlanHatasi("İlan sen incelerken düzenlenmiş. İşlem yapılmadı; güncel hâlini okuyup yeniden karar ver.")
    return [getattr(AcilCagri, alan) == getattr(cagri, alan) for alan in AcilCagri.DUZENLENEBILIR]


@_islem
def onayla(cagri, yonetici, iz):
    """UC-08: onay + eşleştirme + günlük tek işlemde. Dönüş: (bildirim sayısı, bildirim alan kullanıcı id'leri).

    iz: yöneticinin ekranındaki içeriğin izi (AcilCagri.icerik_izi).
    """
    if cagri.son_gecerlilik <= utcnow():
        gecis_yap(cagri, "suresi_doldu")
        db.session.commit()
        raise IlanHatasi("İlanın geçerlilik süresi dolmuş; onaylanamaz.")
    if cagri.durum != "incelemede":
        raise GecisHatasi("Bu ilan artık incelemede değil.")
    gecis_yap(cagri, "aktif", kosullar=_gorulen_icerik(cagri, iz))
    onceki = db.session.scalar(select(func.coalesce(func.max(Bildirim.bildirim_id), 0)))
    sayi = eslesen_gonullulere_bildir(cagri.cagri_id)
    alicilar = list(db.session.scalars(
        select(Bildirim.kullanici_id).where(Bildirim.cagri_id == cagri.cagri_id, Bildirim.bildirim_id > onceki)
    ))
    log_yaz(yonetici.kullanici_id, "ONAYLA", cagri.cagri_id, f"{sayi} gönüllüye bildirim üretildi")
    return sayi, alicilar


@_islem
def reddet(cagri, yonetici, gerekce, iz):
    """UC-08: red gerekçesi zorunlu."""
    gerekce = (gerekce or "").strip()
    if len(gerekce) < 5:
        raise IlanHatasi("Red gerekçesi en az 5 karakter olmalı.")
    if cagri.durum != "incelemede":
        raise GecisHatasi("Bu ilan artık incelemede değil.")
    gecis_yap(cagri, "reddedildi", kosullar=_gorulen_icerik(cagri, iz), ret_gerekcesi=gerekce)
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


@_islem
def yardim_bildir(cagri, kullanici, istiyor):
    """Eşleşen gönüllü "Yardımcı olabilirim" der veya geri çeker. Yeniden dokunmak sayıyı artırmaz.

    Bildirmek için ilan yayında olmalı; geri çekmek her zaman serbesttir.
    """
    bildirim = db.session.scalar(select(Bildirim).where(
        Bildirim.kullanici_id == kullanici.kullanici_id, Bildirim.cagri_id == cagri.cagri_id))
    if bildirim is None:
        raise PermissionError("Bu ilanla eşleşmedin.")
    if not istiyor:
        bildirim.yardim_tarihi = None
        return
    if cagri.gorunen_durum != "aktif":
        raise IlanHatasi("Bu ilan artık yayında değil; yardım bildirimi yapılamaz.")
    if bildirim.yardim_tarihi is None:
        bildirim.yardim_tarihi = utcnow()
