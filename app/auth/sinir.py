"""Kaba kuvvet koruması: başarısız denemeleri veritabanında sayar (çoklu süreçte de çalışır).

Anahtarlar: e-posta (SHA-256 özeti, küçük harf) ve IP adresi. Pencere içinde sınır aşılırsa parola
hiç denenmeden reddedilir (HTTP 429). Başarılı girişte e-posta sayacı sıfırlanır.
"""
import hashlib
from datetime import timedelta

from flask import current_app, request
from sqlalchemy import delete, func, select

from ..extensions import db
from ..models import GirisDenemesi
from ..zaman import utcnow


def _eposta_anahtari(eposta):
    ozet = hashlib.sha256((eposta or "").strip().lower().encode("utf-8")).hexdigest()[:40]
    return "e:" + ozet


def _ip_anahtari():
    return "ip:" + (request.remote_addr or "bilinmiyor")[:60]


def _say(anahtar, pencere_basi):
    return db.session.scalar(
        select(func.count()).select_from(GirisDenemesi)
        .where(GirisDenemesi.anahtar == anahtar, GirisDenemesi.zaman > pencere_basi)
    )


def _pencere():
    return utcnow() - timedelta(minutes=current_app.config["GIRIS_PENCERE_DK"])


def sifirlama_izni(eposta):
    """Parola yenileme isteğini sayar; pencere içinde e-posta başına 3, IP başına 10 isteğe izin verir."""
    e, ip, pb = "s" + _eposta_anahtari(eposta), "s" + _ip_anahtari(), _pencere()
    izin = _say(e, pb) < 3 and _say(ip, pb) < 10
    if izin:
        simdi = utcnow()
        db.session.add_all([GirisDenemesi(anahtar=e, zaman=simdi), GirisDenemesi(anahtar=ip, zaman=simdi)])
        db.session.commit()
    return izin


def engelli_mi(eposta):
    """Sınır aşıldıysa True. E-posta kayıtlı olmasa da aynı davranır (hesap varlığı sızmaz)."""
    pb = _pencere()
    return (
        _say(_eposta_anahtari(eposta), pb) >= current_app.config["GIRIS_EPOSTA_SINIRI"]
        or _say(_ip_anahtari(), pb) >= current_app.config["GIRIS_IP_SINIRI"]
    )


def basarisiz_kaydet(eposta):
    simdi = utcnow()
    db.session.add_all([GirisDenemesi(anahtar=_eposta_anahtari(eposta), zaman=simdi),
                        GirisDenemesi(anahtar=_ip_anahtari(), zaman=simdi)])
    # Pencerenin 4 katından eski kayıtları temizle (tablo şişmesin)
    eski = simdi - timedelta(minutes=4 * current_app.config["GIRIS_PENCERE_DK"])
    db.session.execute(delete(GirisDenemesi).where(GirisDenemesi.zaman < eski))
    db.session.commit()


def basarili(eposta):
    db.session.execute(delete(GirisDenemesi).where(GirisDenemesi.anahtar == _eposta_anahtari(eposta)))
    db.session.commit()
