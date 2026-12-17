from flask import flash, g, redirect, render_template, url_for
from sqlalchemy import select, update

from ..auth.utils import login_required
from ..extensions import db
from ..models import AcilCagri, Bildirim
from . import bp


@bp.get("/bildirimler")
@login_required
def liste():
    """UC-06: yalnızca kendi bildirimlerin; iletişim bilgisi bu listede yok."""
    satirlar = db.session.execute(
        select(Bildirim, AcilCagri)
        .join(AcilCagri, AcilCagri.cagri_id == Bildirim.cagri_id)
        .where(Bildirim.kullanici_id == g.user.kullanici_id)
        .order_by(Bildirim.gonderim_tarihi.desc(), Bildirim.bildirim_id.desc())
        .limit(100)
    ).all()
    return render_template("bildirim/liste.html", satirlar=satirlar)


@bp.post("/bildirimler/tumunu-oku")
@login_required
def tumunu_oku():
    db.session.execute(
        update(Bildirim).where(Bildirim.kullanici_id == g.user.kullanici_id, Bildirim.okundu.is_(False)).values(okundu=True)
    )
    db.session.commit()
    flash("Tüm bildirimler okundu olarak işaretlendi.", "info")
    return redirect(url_for("bildirim.liste"))
