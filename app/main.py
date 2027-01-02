from flask import Blueprint, render_template
from sqlalchemy import func, select

from .extensions import db
from .istatistik import genel_sayilar, kan_grubu_kirilimi, sehir_kirilimi, uye_kosulu
from .models import Kullanici
from .sabitler import ISTATISTIK_ESIGI

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    sayilar = genel_sayilar()
    izinli = db.session.scalar(
        select(func.count()).select_from(Kullanici).where(*uye_kosulu(), Kullanici.bildirim_izni.is_(True))
    )
    izin_orani = round(100 * izinli / sayilar["uye_sayisi"]) if sayilar["uye_sayisi"] else None
    return render_template("index.html", izin_orani=izin_orani, **sayilar)


@bp.get("/istatistikler")
def istatistikler():
    """Herkese açık; yalnızca toplam sayılar (kurallar: istatistik.py)."""
    return render_template(
        "istatistikler.html", kan_gruplari=kan_grubu_kirilimi(), sehirler=sehir_kirilimi(),
        esik=ISTATISTIK_ESIGI, **genel_sayilar(),
    )


@bp.get("/saglik")
def saglik():
    """Barındırıcı ve Docker sağlık denetimi: veritabanına ulaşılabiliyor mu?"""
    db.session.execute(select(1))
    return {"durum": "ok"}


@bp.get("/kvkk")
def kvkk():
    return render_template("kvkk.html")
