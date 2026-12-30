from flask import flash, g, redirect, render_template, url_for
from sqlalchemy import select

from ..auth.utils import login_required
from ..extensions import db
from ..models import AcilCagri, Bildirim, utcnow
from ..zaman import bugun
from . import bp
from .forms import ProfilForm


@bp.get("/panel")
@login_required
def panel():
    kullanici = g.user
    cagrilar = db.session.execute(
        select(AcilCagri, Bildirim)
        .join(Bildirim, Bildirim.cagri_id == AcilCagri.cagri_id)
        .where(
            Bildirim.kullanici_id == kullanici.kullanici_id, AcilCagri.durum == "aktif",
            AcilCagri.son_gecerlilik > utcnow(),
        )
        .order_by(AcilCagri.olusturma_tarihi.desc())
        .limit(10)
    ).all()
    son_bagis = max((b.bagis_tarihi for b in kullanici.bagislar), default=None)
    gecen_gun = (bugun() - son_bagis).days if son_bagis else None
    return render_template(
        "profil/panel.html", cagrilar=cagrilar, son_bagis=son_bagis,
        gecen_gun=gecen_gun, bagis_sayisi=len(kullanici.bagislar),
    )


@bp.route("/profil", methods=["GET", "POST"])
@login_required
def profil():
    kullanici = g.user
    form = ProfilForm(obj=kullanici)
    if form.validate_on_submit():
        kullanici.ad_soyad = form.ad_soyad.data
        kullanici.telefon = form.telefon.data or None
        kullanici.sehir = form.sehir.data
        kullanici.kan_grubu = form.kan_grubu.data
        kullanici.bildirim_izni = bool(form.bildirim_izni.data)
        kullanici.eposta_izni = bool(form.eposta_izni.data)
        db.session.commit()
        flash("Profilin güncellendi.", "success")
        return redirect(url_for("profil.profil"))
    return render_template("profil/profil.html", form=form), (400 if form.errors else 200)
