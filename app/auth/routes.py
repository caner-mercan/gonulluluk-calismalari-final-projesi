from flask import current_app, flash, g, make_response, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Kullanici, utcnow
from ..security import hash_password, verify_password
from . import bp, sifirlama, sinir
from .forms import GirisForm, KayitForm, SifirlamaIstekForm, YeniParolaForm
from .utils import guvenli_hedef, login_required

# Kullanıcı bulunamadığında da hash doğrulaması yapılır; yanıt süresi hesabın varlığını belli etmesin.
_SAHTE_HASH = None


def _sahte_hash():
    global _SAHTE_HASH
    if _SAHTE_HASH is None:
        _SAHTE_HASH = hash_password("sahte-parola-1")
    return _SAHTE_HASH


@bp.route("/kayit", methods=["GET", "POST"])
def kayit():
    if g.user:
        return redirect(url_for("profil.panel"))
    form = KayitForm()
    if form.validate_on_submit():
        kullanici = Kullanici(
            ad_soyad=form.ad_soyad.data,
            eposta=form.eposta.data,
            telefon=form.telefon.data or None,
            sehir=form.sehir.data,
            kan_grubu=form.kan_grubu.data,
            rol=form.rol.data,  # yalnızca SelectField seçenekleri: 'yonetici' kayıtla verilemez
            bildirim_izni=bool(form.bildirim_izni.data),
            eposta_izni=bool(form.eposta_izni.data),
            kvkk_onay_tarihi=utcnow(),
        )
        kullanici.set_password(form.sifre.data)
        db.session.add(kullanici)
        try:
            db.session.commit()
        except IntegrityError:  # aynı anda aynı e-posta ile iki kayıt
            db.session.rollback()
            form.eposta.errors.append("Bu e-posta ile zaten bir hesap var. Giriş yapmayı dene.")
        else:
            flash("Kaydın oluşturuldu. Şimdi giriş yapabilirsin.", "success")
            return redirect(url_for("auth.giris"))
    return render_template("auth/kayit.html", form=form), (400 if form.errors else 200)


@bp.route("/giris", methods=["GET", "POST"])
def giris():
    if g.user:
        return redirect(url_for("profil.panel"))
    form = GirisForm()
    if form.validate_on_submit():
        if sinir.engelli_mi(form.eposta.data):
            flash("Çok fazla başarısız deneme yaptın. Lütfen 15 dakika sonra tekrar dene.", "danger")
            yanit = make_response(render_template("auth/giris.html", form=form), 429)
            yanit.headers["Retry-After"] = str(current_app.config["GIRIS_PENCERE_DK"] * 60)
            return yanit
        kullanici = db.session.query(Kullanici).filter_by(eposta=form.eposta.data).first()
        hash_degeri = kullanici.sifre_hash if kullanici else _sahte_hash()
        dogru = verify_password(hash_degeri, form.sifre.data)
        if kullanici and kullanici.aktif_mi and dogru:
            sinir.basarili(form.eposta.data)
            session.clear()  # oturum sabitleme (session fixation) saldırısına karşı yeni oturum
            session["user_id"] = kullanici.kullanici_id
            session["parola_izi"] = kullanici.parola_izi()
            session.permanent = True  # PERMANENT_SESSION_LIFETIME: hareketsizlik zaman aşımı
            hedef = guvenli_hedef(request.args.get("next"))
            return redirect(hedef or url_for("profil.panel"))
        sinir.basarisiz_kaydet(form.eposta.data)
        flash("E-posta veya parola hatalı.", "danger")  # genel mesaj: hangisinin yanlış olduğu söylenmez
        return render_template("auth/giris.html", form=form), 401
    return render_template("auth/giris.html", form=form), (400 if form.errors else 200)


@bp.route("/parolami-unuttum", methods=["GET", "POST"])
def parolami_unuttum():
    form = SifirlamaIstekForm()
    acik = sifirlama.acik_mi()
    if acik and form.validate_on_submit():
        if sinir.sifirlama_izni(form.eposta.data):
            kullanici = db.session.query(Kullanici).filter_by(eposta=form.eposta.data).first()
            if kullanici and kullanici.aktif_mi:
                sifirlama.baglanti_gonder(kullanici)
        # Hesap olsa da olmasa da, sınır aşılsa da aynı yanıt: hangi e-postanın kayıtlı olduğu öğrenilemez
        flash("Bu e-posta ile bir hesap varsa yenileme bağlantısı gönderildi. Gelen kutunu ve spam klasörünü kontrol et.", "info")
        return redirect(url_for("auth.giris"))
    return render_template("auth/parolami_unuttum.html", form=form, acik=acik), (400 if form.errors else 200)


@bp.route("/parola-sifirla/<belirtec>", methods=["GET", "POST"])
def parola_sifirla(belirtec):
    kullanici = sifirlama.belirtec_coz(belirtec)
    if kullanici is None:
        flash("Bağlantı geçersiz, kullanılmış veya süresi dolmuş. Yeni bir bağlantı iste.", "warning")
        return redirect(url_for("auth.parolami_unuttum"))
    form = YeniParolaForm()
    if form.validate_on_submit():
        kullanici.set_password(form.sifre.data)
        db.session.commit()
        sinir.basarili(kullanici.eposta)
        session.clear()
        flash("Parolan yenilendi. Yeni parolanla giriş yapabilirsin.", "success")
        return redirect(url_for("auth.giris"))
    return render_template("auth/parola_sifirla.html", form=form), (400 if form.errors else 200)


@bp.post("/cikis")
@login_required
def cikis():
    session.clear()
    flash("Çıkış yaptın.", "info")
    return redirect(url_for("main.index"))
