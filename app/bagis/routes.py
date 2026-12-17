from flask import abort, flash, g, redirect, render_template, url_for
from sqlalchemy import select

from ..auth.utils import login_required
from ..extensions import db
from ..models import BagisKaydi
from ..zaman import bugun
from . import bp
from .forms import BagisForm


def _liste(kullanici_id):
    return db.session.scalars(
        select(BagisKaydi).where(BagisKaydi.kullanici_id == kullanici_id)
        .order_by(BagisKaydi.bagis_tarihi.desc(), BagisKaydi.bagis_id.desc())
    ).all()


@bp.route("/bagis", methods=["GET", "POST"])
@login_required
def liste():
    """UC-05: kendi bağış geçmişin ve son bağıştan geçen gün sayısı (yalnızca bilgi)."""
    form = BagisForm()
    if form.validate_on_submit():
        db.session.add(BagisKaydi(
            kullanici_id=g.user.kullanici_id, bagis_tarihi=form.bagis_tarihi.data,
            bagis_noktasi=form.bagis_noktasi.data or None, aciklama_notu=form.aciklama_notu.data or None,
        ))
        db.session.commit()
        flash("Bağış kaydın eklendi.", "success")
        return redirect(url_for("bagis.liste"))
    kayitlar = _liste(g.user.kullanici_id)
    gecen_gun = (bugun() - kayitlar[0].bagis_tarihi).days if kayitlar else None
    return render_template(
        "bagis/liste.html", form=form, kayitlar=kayitlar, gecen_gun=gecen_gun, bugun=bugun().isoformat(),
    ), (400 if form.errors else 200)


@bp.post("/bagis/<int:bagis_id>/sil")
@login_required
def sil(bagis_id):
    kayit = db.get_or_404(BagisKaydi, bagis_id)
    if kayit.kullanici_id != g.user.kullanici_id:
        abort(403)
    db.session.delete(kayit)
    db.session.commit()
    flash("Bağış kaydı silindi.", "info")
    return redirect(url_for("bagis.liste"))
