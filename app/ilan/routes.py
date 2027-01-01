from flask import abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import func, select

from ..auth.utils import login_required, role_required
from ..extensions import db
from ..models import AcilCagri, Bildirim, utcnow
from ..sabitler import ILAN_ACABILEN_ROLLER, ILLER, KAN_GRUPLARI
from . import bp, servis
from .forms import IlanForm

SAYFA_BOYUTU = 20


@bp.get("/ilanlar")
@login_required
def liste():
    """UC-04: aktif çağrılar. İletişim bilgisi listede hiç gösterilmez."""
    sehir = request.args.get("sehir", "")
    kan = request.args.get("kan_grubu", "")
    sehir = sehir if sehir in ILLER else ""
    kan = kan if kan in KAN_GRUPLARI else ""
    benim = (g.user.sehir, g.user.kan_grubu)
    if request.args.get("uygun") == "1":  # tek dokunuş: profildeki şehir ve kan grubu (adrese yazılmaz)
        sehir, kan = benim
    sirala = "sure" if request.args.get("sirala") == "sure" else ""
    try:
        sayfa = max(1, int(request.args.get("sayfa", 1)))
    except ValueError:
        sayfa = 1

    sorgu = servis.aktif_ilanlar()
    if sehir:
        sorgu = sorgu.where(AcilCagri.sehir == sehir)
    if kan:
        sorgu = sorgu.where(AcilCagri.kan_grubu == kan)
    toplam = db.session.scalar(select(func.count()).select_from(sorgu.subquery()))
    if sirala:
        siralama = (AcilCagri.son_gecerlilik, AcilCagri.cagri_id)
    else:
        siralama = (AcilCagri.olusturma_tarihi.desc(), AcilCagri.cagri_id.desc())
    ilanlar = db.session.scalars(
        sorgu.order_by(*siralama)
        .limit(SAYFA_BOYUTU).offset((sayfa - 1) * SAYFA_BOYUTU)
    ).all()
    eslesenler = set(db.session.scalars(
        select(Bildirim.cagri_id).where(Bildirim.kullanici_id == g.user.kullanici_id)
    ))
    return render_template(
        "ilan/liste.html", ilanlar=ilanlar, eslesenler=eslesenler, sehir=sehir, kan=kan,
        sayfa=sayfa, toplam=toplam, sayfa_sayisi=max(1, -(-toplam // SAYFA_BOYUTU)),
        iller=ILLER, kan_gruplari=KAN_GRUPLARI, uygun=(sehir, kan) == benim, sirala=sirala,
    )


@bp.route("/ilan/yeni", methods=["GET", "POST"])
@role_required(*ILAN_ACABILEN_ROLLER)
def yeni():
    form = IlanForm()
    if request.method == "GET":
        form.sehir.data = g.user.sehir
    if form.validate_on_submit():
        try:
            servis.ilan_olustur(
                g.user, sehir=form.sehir.data, kan_grubu=form.kan_grubu.data, kurum_adi=form.kurum_adi.data,
                iletisim=form.iletisim.data, aciklama=form.aciklama.data,
                gecerlilik_saat=int(form.gecerlilik_saat.data),
            )
        except servis.IlanHatasi as e:
            form.form_errors.append(str(e))
        else:
            flash("İlanın alındı. Yönetici onayından sonra eşleşen gönüllülere iletilecek.", "success")
            return redirect(url_for("ilan.ilanlarim"))
    return render_template("ilan/yeni.html", form=form), (400 if form.errors else 200)


@bp.route("/ilan/<int:cagri_id>/duzenle", methods=["GET", "POST"])
@login_required
def duzenle(cagri_id):
    """İlan sahibi, yalnızca onay bekleyen ilanını düzenler."""
    cagri = db.get_or_404(AcilCagri, cagri_id)
    if cagri.olusturan_id != g.user.kullanici_id:
        abort(404)  # başkasının ilanının varlığı sızdırılmaz
    if not cagri.duzenlenebilir_mi:
        flash(servis.DUZENLENEMEZ, "warning")
        return redirect(url_for("ilan.ilanlarim"))
    form = IlanForm(obj=cagri)
    if request.method == "GET":
        form.gecerlilik_saat.data = str(round((cagri.son_gecerlilik - cagri.olusturma_tarihi).total_seconds() / 3600))
    if form.validate_on_submit():
        try:
            servis.duzenle(
                cagri, g.user, sehir=form.sehir.data, kan_grubu=form.kan_grubu.data, kurum_adi=form.kurum_adi.data,
                iletisim=form.iletisim.data, aciklama=form.aciklama.data,
                gecerlilik_saat=int(form.gecerlilik_saat.data),
            )
        except servis.GecisHatasi as e:
            flash(str(e), "warning")
            return redirect(url_for("ilan.ilanlarim"))
        except servis.IlanHatasi as e:
            form.form_errors.append(str(e))
        else:
            flash("İlanın güncellendi. Yönetici onayı bekliyor.", "success")
            return redirect(url_for("ilan.ilanlarim"))
    return render_template("ilan/yeni.html", form=form, cagri=cagri), (400 if form.errors else 200)


@bp.get("/ilanlarim")
@role_required(*ILAN_ACABILEN_ROLLER)
def ilanlarim():
    """F-12: kullanıcı yalnızca kendi ilanlarını görür."""
    ilanlar = db.session.scalars(
        select(AcilCagri).where(AcilCagri.olusturan_id == g.user.kullanici_id)
        .order_by(AcilCagri.olusturma_tarihi.desc(), AcilCagri.cagri_id.desc())
    ).all()
    yardim = servis.yardim_sayilari([c.cagri_id for c in ilanlar if c.gorunen_durum == "aktif"])
    return render_template("ilan/ilanlarim.html", ilanlar=ilanlar, yardim=yardim)


@bp.get("/ilan/<int:cagri_id>")
@login_required
def detay(cagri_id):
    cagri = db.get_or_404(AcilCagri, cagri_id)
    kullanici = g.user
    sahibi = cagri.olusturan_id == kullanici.kullanici_id
    herkese_acik = cagri.durum == "aktif" and cagri.son_gecerlilik > utcnow()
    bildirim = db.session.scalar(
        select(Bildirim).where(
            Bildirim.kullanici_id == kullanici.kullanici_id, Bildirim.cagri_id == cagri.cagri_id
        )
    )
    if not (sahibi or kullanici.yonetici_mi or herkese_acik or bildirim):
        abort(404)  # yayında olmayan ilanın varlığı başkalarına sızdırılmaz
    # İletişim: yalnızca sahibine, yöneticiye veya (ilan hâlâ yayındaysa) eşleşen gönüllüye
    iletisim_goster = sahibi or kullanici.yonetici_mi or (herkese_acik and bildirim is not None)
    if bildirim is not None and not bildirim.okundu:
        bildirim.okundu = True
        db.session.commit()
    return render_template(
        "ilan/detay.html", cagri=cagri, iletisim_goster=iletisim_goster, sahibi=sahibi,
        eslesti=bildirim is not None, herkese_acik=herkese_acik,
        yardim_bildirdi=bildirim is not None and bildirim.yardim_tarihi is not None,
        # Sayı yalnızca ilan sahibine gösterilir
        yardim_sayisi=servis.yardim_sayilari([cagri.cagri_id]).get(cagri.cagri_id, 0) if sahibi and herkese_acik else None,
    )


@bp.post("/ilan/<int:cagri_id>/yardim")
@login_required
def yardim(cagri_id):
    """Eşleşen gönüllü yardımcı olabileceğini bildirir (islem=bildir) veya geri çeker (islem=geri_cek)."""
    islem = request.form.get("islem", "")
    if islem not in ("bildir", "geri_cek"):
        abort(400)
    cagri = db.get_or_404(AcilCagri, cagri_id)
    try:
        servis.yardim_bildir(cagri, g.user, islem == "bildir")
    except PermissionError:
        abort(404)  # eşleşmeyene ilanın varlığı sızdırılmaz
    except servis.IlanHatasi as e:
        flash(str(e), "warning")
    else:
        flash("Yardımcı olabileceğin ilan sahibine sayı olarak iletildi. Görüşmek için ilandaki iletişim bilgisini kullan."
              if islem == "bildir" else "Yardım bildirimini geri çektin.", "success")
    return redirect(url_for("ilan.detay", cagri_id=cagri_id))


@bp.post("/ilan/<int:cagri_id>/kapat")
@login_required
def kapat(cagri_id):
    cagri = db.get_or_404(AcilCagri, cagri_id)
    islem = request.form.get("islem", "")
    try:
        servis.kapat(cagri, g.user, islem)
    except PermissionError:
        abort(403)
    except servis.IlanHatasi as e:
        flash(str(e), "warning")
    else:
        flash("İlan kapatıldı.", "success")
    sahibi = cagri.olusturan_id == g.user.kullanici_id
    return redirect(url_for("ilan.ilanlarim") if sahibi else url_for("admin.ilanlar"))
