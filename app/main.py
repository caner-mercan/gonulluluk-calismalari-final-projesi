from flask import Blueprint, render_template
from sqlalchemy import func, select

from .extensions import db
from .ilan.servis import aktif_ilanlar
from .models import AcilCagri, Kullanici

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    # Yayındaki ilan = aktif VE süresi dolmamış (süre sonu işi gecikse bile sayı doğru kalır)
    aktif_ilan = db.session.scalar(select(func.count()).select_from(aktif_ilanlar().subquery()))
    karsilanan = db.session.scalar(
        select(func.count()).select_from(AcilCagri).where(AcilCagri.durum == "karsilandi")
    )
    uyeler = select(func.count()).select_from(Kullanici).where(
        Kullanici.aktif_mi.is_(True), Kullanici.rol != "yonetici"
    )
    uye_sayisi = db.session.scalar(uyeler)
    izinli = db.session.scalar(uyeler.where(Kullanici.bildirim_izni.is_(True)))
    izin_orani = round(100 * izinli / uye_sayisi) if uye_sayisi else None
    return render_template(
        "index.html",
        aktif_ilan=aktif_ilan, karsilanan=karsilanan,
        uye_sayisi=uye_sayisi, izin_orani=izin_orani,
    )


@bp.get("/saglik")
def saglik():
    """Barındırıcı ve Docker sağlık denetimi: veritabanına ulaşılabiliyor mu?"""
    db.session.execute(select(1))
    return {"durum": "ok"}


@bp.get("/kvkk")
def kvkk():
    return render_template("kvkk.html")
