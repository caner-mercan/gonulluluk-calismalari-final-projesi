import json
import time

from flask import Response, abort, current_app, make_response, flash, g, redirect, render_template, session, url_for
from flask_wtf import FlaskForm
from sqlalchemy import select
from wtforms import PasswordField, StringField
from wtforms.validators import DataRequired, EqualTo, Length

from ..auth import sinir
from ..auth.forms import parola_kurali
from ..auth.utils import login_required
from ..extensions import db
from ..models import AcilCagri, BagisKaydi, Bildirim
from . import bp, servis

ONAY_SURESI = 300  # saniye: parola doğrulaması ile son onay arasındaki en çok süre


class ParolaForm(FlaskForm):
    sifre = PasswordField("Parolan", validators=[DataRequired("Parolanı gir.")])


class OnayForm(FlaskForm):
    onay_metni = StringField("Onay", validators=[DataRequired("Onay için SIL yaz.")])


class ParolaDegistirForm(FlaskForm):
    sifre = PasswordField("Şimdiki parolan", validators=[DataRequired("Şimdiki parolanı gir.")])
    yeni_sifre = PasswordField(
        "Yeni parola",
        validators=[DataRequired("Yeni parola gerekli."), Length(8, 128, "Parola 8–128 karakter olmalı."), parola_kurali],
    )
    yeni_tekrar = PasswordField(
        "Yeni parola (tekrar)",
        validators=[DataRequired("Yeni parolayı tekrar gir."), EqualTo("yeni_sifre", "Parolalar eşleşmiyor.")],
    )


def _cok_fazla_deneme(sablon, form):
    flash("Çok fazla başarısız deneme yaptın. Lütfen 15 dakika sonra tekrar dene.", "danger")
    yanit = make_response(render_template(sablon, form=form), 429)
    yanit.headers["Retry-After"] = str(current_app.config["GIRIS_PENCERE_DK"] * 60)
    return yanit


@bp.route("/hesap/parola", methods=["GET", "POST"])
@login_required
def parola():
    """Parola değiştirme: şimdiki parola doğrulanır, deneme sınırı girişle ortaktır."""
    form = ParolaDegistirForm()
    if form.validate_on_submit():
        if sinir.engelli_mi(g.user.eposta):
            return _cok_fazla_deneme("hesap/parola.html", form)
        if not g.user.check_password(form.sifre.data):
            sinir.basarisiz_kaydet(g.user.eposta)
            flash("Şimdiki parolan hatalı.", "danger")
            return render_template("hesap/parola.html", form=form), 401
        g.user.set_password(form.yeni_sifre.data)
        db.session.commit()
        session["parola_izi"] = g.user.parola_izi()  # bu oturum sürer, diğer cihazlardakiler kapanır
        sinir.basarili(g.user.eposta)
        flash("Parolan değiştirildi.", "success")
        return redirect(url_for("profil.profil"))
    return render_template("hesap/parola.html", form=form), (400 if form.errors else 200)


def _sil_onay_metni_dogru(metin):
    return (metin or "").strip().replace("İ", "I").replace("ı", "I").upper() == "SIL"


@bp.route("/hesap/sil", methods=["GET", "POST"])
@login_required
def sil():
    """1. aşama: parola ile yeniden doğrulama."""
    if g.user.yonetici_mi:
        abort(403)  # denetim günlüğü bütünlüğü: yönetici hesabı bu ekrandan silinemez
    form = ParolaForm()
    if form.validate_on_submit():
        if sinir.engelli_mi(g.user.eposta):
            return _cok_fazla_deneme("hesap/sil.html", form)
        if g.user.check_password(form.sifre.data):
            session["silme_dogrulandi"] = int(time.time())
            return render_template("hesap/onay.html", form=OnayForm())
        sinir.basarisiz_kaydet(g.user.eposta)
        flash("Parola hatalı.", "danger")
        return render_template("hesap/sil.html", form=form), 401
    session.pop("silme_dogrulandi", None)
    return render_template("hesap/sil.html", form=form), (400 if form.errors else 200)


@bp.post("/hesap/sil/onay")
@login_required
def sil_onay():
    """2. aşama: süreli ve yazılı son onay; ardından kalıcı silme."""
    if g.user.yonetici_mi:
        abort(403)
    dogrulama = session.get("silme_dogrulandi")
    if not dogrulama or time.time() - dogrulama > ONAY_SURESI:
        session.pop("silme_dogrulandi", None)
        flash("Doğrulamanın süresi doldu. Baştan başla.", "warning")
        return redirect(url_for("hesap.sil"))
    form = OnayForm()
    if not form.validate_on_submit() or not _sil_onay_metni_dogru(form.onay_metni.data):
        flash("Onay için kutuya SIL yazmalısın.", "danger")
        return render_template("hesap/onay.html", form=form), 400
    servis.hesabi_sil(g.user)
    session.clear()
    flash("Hesabın ve kişisel verilerin silindi.", "success")
    return redirect(url_for("main.index"))


@bp.get("/hesap/veri-indir")
@login_required
def veri_indir():
    """KVKK erişim/taşınabilirlik: kendi verilerinin JSON dökümü (parola özeti dahil değildir)."""
    k = g.user
    veri = {
        "profil": {
            "ad_soyad": k.ad_soyad, "eposta": k.eposta, "telefon": k.telefon, "sehir": k.sehir,
            "kan_grubu": k.kan_grubu, "rol": k.rol, "bildirim_izni": k.bildirim_izni, "eposta_izni": k.eposta_izni,
            "kvkk_onay_tarihi": k.kvkk_onay_tarihi.isoformat(), "kayit_tarihi": k.kayit_tarihi.isoformat(),
        },
        "bagis_kayitlari": [
            {"tarih": b.bagis_tarihi.isoformat(), "nokta": b.bagis_noktasi, "not": b.aciklama_notu}
            for b in db.session.scalars(select(BagisKaydi).where(BagisKaydi.kullanici_id == k.kullanici_id)
                                        .order_by(BagisKaydi.bagis_tarihi))
        ],
        "bildirimler": [
            {"ilan_id": b.cagri_id, "gonderim": b.gonderim_tarihi.isoformat(), "okundu": b.okundu,
             "yardim_bildirimi": b.yardim_tarihi.isoformat() if b.yardim_tarihi else None}
            for b in db.session.scalars(select(Bildirim).where(Bildirim.kullanici_id == k.kullanici_id))
        ],
        "acilan_ilanlar": [
            {"id": c.cagri_id, "kurum": c.kurum_adi, "sehir": c.sehir, "kan_grubu": c.kan_grubu,
             "iletisim": c.iletisim, "aciklama": c.aciklama, "durum": c.durum,
             "olusturma": c.olusturma_tarihi.isoformat()}
            for c in db.session.scalars(select(AcilCagri).where(AcilCagri.olusturan_id == k.kullanici_id))
        ],
    }
    return Response(
        json.dumps(veri, ensure_ascii=False, indent=2), mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=kandostum-verilerim.json"},
    )
