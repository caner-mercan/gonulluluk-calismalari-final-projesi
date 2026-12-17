"""Veritabanından bağımsız iş sorguları (SQLite ve PostgreSQL'de aynı çalışır)."""
from sqlalchemy import insert, literal, select, update

from .extensions import db
from .models import AcilCagri, Bildirim, Kullanici, YoneticiLog, utcnow


def eslesen_gonullulere_bildir(cagri_id: int) -> int:
    """UC-13: aktif ilan için aynı şehir ve aynı kan grubundaki gönüllülere bildirim üretir.

    Kurallar: bildirim_izni açık, hesap aktif, rol gonullu/talep_sahibi, ilan sahibi hariç.
    Daha önce bildirim gönderilmiş kullanıcıya tekrar göndermez (idempotent).
    Kan grubu tam eşleşir; 'evrensel verici' mantığı yoktur, uygunluğu sağlık kuruluşu belirler.
    Dönüş: yeni oluşturulan bildirim sayısı. Çağıran commit eder.
    """
    cagri = db.session.get(AcilCagri, cagri_id)
    if cagri is None or cagri.durum != "aktif":
        return 0

    zaten = select(Bildirim.kullanici_id).where(Bildirim.cagri_id == cagri_id)
    aday = select(Kullanici.kullanici_id, literal(cagri_id)).where(
        Kullanici.sehir == cagri.sehir,
        Kullanici.kan_grubu == cagri.kan_grubu,
        Kullanici.bildirim_izni.is_(True),
        Kullanici.aktif_mi.is_(True),
        Kullanici.rol.in_(("gonullu", "talep_sahibi")),
        Kullanici.kullanici_id.not_in(zaten),
    )
    if cagri.olusturan_id is not None:
        aday = aday.where(Kullanici.kullanici_id != cagri.olusturan_id)

    sonuc = db.session.execute(
        insert(Bildirim).from_select(["kullanici_id", "cagri_id"], aday)
    )
    return sonuc.rowcount or 0


def suresi_dolanlari_kapat(simdi=None) -> int:
    """UC-10: süresi dolan aktif VE onay bekleyen ilanları 'suresi_doldu' yapar (GECISLER ile uyumlu). Çağıran commit eder."""
    simdi = simdi or utcnow()
    sonuc = db.session.execute(
        update(AcilCagri)
        .where(AcilCagri.durum.in_(("aktif", "incelemede")), AcilCagri.son_gecerlilik <= simdi)
        .values(durum="suresi_doldu")
    )
    return sonuc.rowcount or 0


def log_yaz(yonetici_id, islem_turu, hedef_cagri_id=None, detay=None):
    """Salt-ekleme günlüğüne satır ekler. Çağıran commit eder."""
    kayit = YoneticiLog(
        yonetici_id=yonetici_id,
        islem_turu=islem_turu,
        hedef_cagri_id=hedef_cagri_id,
        islem_detayi=detay,
    )
    db.session.add(kayit)
    return kayit
