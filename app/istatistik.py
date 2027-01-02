"""Herkese açık istatistikler. Yalnızca toplam sayılar; kişiye ulaşılabilecek ayrıntı dışarı verilmez.

Kırılımlarda (kan grubu, şehir) kesin sayı hiç gösterilmez: 5'ten azsa "5'ten az" denir, değilse 5'in katına
aşağı yuvarlanır. Kesin sayı verilseydi, yeni bir üye katıldığında artan satırdan kan grubu anlaşılabilirdi.
Kan grubu ile şehir bu yüzden birlikte (çapraz) de verilmez.
"""
from sqlalchemy import func, or_, select

from .extensions import db
from .ilan.servis import aktif_ilanlar
from .models import AcilCagri, Kullanici, YoneticiLog
from .sabitler import ILLER, ISTATISTIK_ESIGI, KAN_GRUPLARI


def uye_kosulu():
    return Kullanici.aktif_mi.is_(True), Kullanici.rol != "yonetici"


def yayinlanan_kosulu():
    """Yönetici onayıyla yayına girmiş ilanlar: hâlâ yayındakiler, karşılananlar ve sonradan süresi dolan / iptal edilenler."""
    onaylananlar = select(YoneticiLog.hedef_cagri_id).where(
        YoneticiLog.islem_turu == "ONAYLA", YoneticiLog.hedef_cagri_id.is_not(None))
    return or_(AcilCagri.durum.in_(("aktif", "karsilandi")), AcilCagri.cagri_id.in_(onaylananlar))


def genel_sayilar():
    def say(model, *kosullar):
        return db.session.scalar(select(func.count()).select_from(model).where(*kosullar))

    return {
        # Yayındaki ilan = aktif VE süresi dolmamış (süre sonu işi gecikse bile sayı doğru kalır)
        "aktif_ilan": db.session.scalar(select(func.count()).select_from(aktif_ilanlar().subquery())),
        "karsilanan": say(AcilCagri, AcilCagri.durum == "karsilandi"),
        "yayinlanan": say(AcilCagri, yayinlanan_kosulu()),
        "uye_sayisi": say(Kullanici, *uye_kosulu()),
    }


def yuvarla(sayi):
    """Gösterilebilecek alt sınır: 5'ten azsa None, değilse 5'in katına aşağı yuvarlanmış sayı."""
    return sayi - sayi % ISTATISTIK_ESIGI if sayi >= ISTATISTIK_ESIGI else None


def _kirilim(alan, degerler):
    """[(değer, üye, yayınlanan ilan)]; sayılar yuvarlanmıştır, kesin sayı şablona hiç ulaşmaz."""
    def grupla(model, *kosullar):
        sutun = getattr(model, alan)
        return dict(db.session.execute(select(sutun, func.count()).where(*kosullar).group_by(sutun)).all())

    uyeler, ilanlar = grupla(Kullanici, *uye_kosulu()), grupla(AcilCagri, yayinlanan_kosulu())
    return [(d, yuvarla(uyeler.get(d, 0)), yuvarla(ilanlar.get(d, 0))) for d in degerler]


def kan_grubu_kirilimi():
    return _kirilim("kan_grubu", KAN_GRUPLARI)


def sehir_kirilimi():
    """Yalnızca üye veya ilan sayısı eşiğe ulaşan şehirler; çok olan önce (eşitse alfabetik)."""
    satirlar = [s for s in _kirilim("sehir", ILLER) if s[1] or s[2]]
    return sorted(satirlar, key=lambda s: (-(s[1] or 0), -(s[2] or 0)))
