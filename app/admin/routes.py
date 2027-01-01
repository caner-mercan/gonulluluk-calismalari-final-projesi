from datetime import datetime, time, timedelta

from flask import abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import func, select

from ..auth.utils import role_required
from ..eposta import bildirim_eposta_gonder
from ..extensions import db
from ..ilan import servis
from ..ilan.forms import RedForm
from ..models import AcilCagri, Kullanici, YoneticiLog, utcnow
from ..sabitler import CAGRI_DURUMLARI, ILLER, ISLEM_TURLERI, KAN_GRUPLARI, SURE_UYARI_SAATI
from ..zaman import UTC, YEREL_SAAT
from . import bp

SAYFA_BOYUTU = 30
KUYRUK_SINIRI = 100


def _suzgec(kaynak):
    """Onay kuyruğu süzgeci (adres satırından veya formdan); listede olmayan değer yok sayılır."""
    sehir, kan = kaynak.get("sehir", ""), kaynak.get("kan_grubu", "")
    return {
        "sehir": sehir if sehir in ILLER else None,
        "kan_grubu": kan if kan in KAN_GRUPLARI else None,
        "sirala": "sure" if kaynak.get("sirala") == "sure" else None,
    }


def _kuyruga_don():
    """Karardan sonra yönetici aynı süzgeçle kuyruğa döner."""
    return redirect(url_for("admin.ilanlar", **_suzgec(request.form)))


@bp.get("/yonetici")
@role_required("yonetici")
def panel():
    sayilar = dict(db.session.execute(select(AcilCagri.durum, func.count()).group_by(AcilCagri.durum)).all())
    uye = db.session.scalar(select(func.count()).select_from(Kullanici))
    return render_template("admin/panel.html", sayilar=sayilar, uye=uye)


@bp.get("/yonetici/ilanlar")
@role_required("yonetici")
def ilanlar():
    """UC-08: onay kuyruğu (varsayılan) ve diğer durumlardaki ilanlar."""
    durum = request.args.get("durum", "incelemede")
    if durum not in CAGRI_DURUMLARI:
        durum = "incelemede"
    suzgec = _suzgec(request.args)
    simdi = utcnow()
    uyari_siniri = simdi + timedelta(hours=SURE_UYARI_SAATI)
    sorgu = select(AcilCagri).where(AcilCagri.durum == durum)
    siralama = (AcilCagri.olusturma_tarihi.desc(), AcilCagri.cagri_id.desc())
    if durum == "incelemede":
        sorgu = sorgu.where(AcilCagri.son_gecerlilik > simdi)  # süresi geçmiş bekleyenler kuyrukta görünmez
        siralama = (AcilCagri.olusturma_tarihi, AcilCagri.cagri_id)
        if suzgec["sirala"]:
            siralama = (AcilCagri.son_gecerlilik, AcilCagri.cagri_id)
    if suzgec["sehir"]:
        sorgu = sorgu.where(AcilCagri.sehir == suzgec["sehir"])
    if suzgec["kan_grubu"]:
        sorgu = sorgu.where(AcilCagri.kan_grubu == suzgec["kan_grubu"])
    toplam = db.session.scalar(select(func.count()).select_from(sorgu.subquery()))
    kayitlar = db.session.scalars(sorgu.order_by(*siralama).limit(KUYRUK_SINIRI)).all()
    return render_template(
        "admin/kuyruk.html", ilanlar=kayitlar, durum=durum, durumlar=CAGRI_DURUMLARI, suzgec=suzgec, toplam=toplam,
        iller=ILLER, kan_gruplari=KAN_GRUPLARI, uyari_siniri=uyari_siniri, uyari_saati=SURE_UYARI_SAATI,
        # Uyarı süzgeçten bağımsızdır: başka şehir seçiliyken de acil ilan gözden kaçmaz
        suresi_az=servis.bekleyen_say(uyari_siniri) if durum == "incelemede" else 0,
    )


@bp.post("/yonetici/ilan/<int:cagri_id>/onayla")
@role_required("yonetici")
def onayla(cagri_id):
    cagri = db.get_or_404(AcilCagri, cagri_id)
    try:
        sayi, alicilar = servis.onayla(cagri, g.user, request.form.get("iz", ""))
    except servis.IlanHatasi as e:
        flash(str(e), "warning")
    else:
        eposta = bildirim_eposta_gonder(cagri, alicilar)  # ayar kapalıysa 0
        flash(f"İlan onaylandı. {sayi} kişiye site içi bildirim gönderildi" + (f", {eposta} kişiye e-posta yollanıyor." if eposta else "."), "success")
    return _kuyruga_don()


@bp.post("/yonetici/ilan/<int:cagri_id>/reddet")
@role_required("yonetici")
def reddet(cagri_id):
    cagri = db.get_or_404(AcilCagri, cagri_id)
    form = RedForm()
    if not form.validate_on_submit():
        flash("Reddetmek için gerekçe (en az 5 karakter) yazmalısın.", "danger")
        return _kuyruga_don(), 303
    try:
        servis.reddet(cagri, g.user, form.gerekce.data, request.form.get("iz", ""))
    except servis.IlanHatasi as e:
        flash(str(e), "warning")
    else:
        flash("İlan reddedildi ve gerekçe kaydedildi.", "info")
    return _kuyruga_don()


@bp.get("/yonetici/gunluk")
@role_required("yonetici")
def gunluk():
    """UC-12 / F-11: salt okunur denetim günlüğü; tarih ve işlem türüyle filtrelenir."""
    tur = request.args.get("islem_turu", "")
    tur = tur if tur in ISLEM_TURLERI else ""

    def tarih(ad):
        try:
            return datetime.strptime(request.args.get(ad, ""), "%Y-%m-%d").date()
        except ValueError:
            return None

    baslangic, bitis = tarih("baslangic"), tarih("bitis")
    sorgu = select(YoneticiLog, Kullanici.ad_soyad).join(Kullanici, Kullanici.kullanici_id == YoneticiLog.yonetici_id)
    if tur:
        sorgu = sorgu.where(YoneticiLog.islem_turu == tur)

    def utc_sinir(gun):  # kullanıcının yerel günü → UTC
        return datetime.combine(gun, time.min, tzinfo=YEREL_SAAT).astimezone(UTC).replace(tzinfo=None)

    if baslangic:
        sorgu = sorgu.where(YoneticiLog.islem_tarihi >= utc_sinir(baslangic))
    if bitis:
        sorgu = sorgu.where(YoneticiLog.islem_tarihi < utc_sinir(bitis + timedelta(days=1)))
    try:
        sayfa = max(1, int(request.args.get("sayfa", 1)))
    except ValueError:
        sayfa = 1
    toplam = db.session.scalar(select(func.count()).select_from(sorgu.subquery()))
    satirlar = db.session.execute(
        sorgu.order_by(YoneticiLog.islem_tarihi.desc(), YoneticiLog.log_id.desc())
        .limit(SAYFA_BOYUTU).offset((sayfa - 1) * SAYFA_BOYUTU)
    ).all()
    return render_template(
        "admin/gunluk.html", satirlar=satirlar, tur=tur, turler=ISLEM_TURLERI, sayfa=sayfa,
        sayfa_sayisi=max(1, -(-toplam // SAYFA_BOYUTU)), toplam=toplam,
        baslangic=baslangic.isoformat() if baslangic else "", bitis=bitis.isoformat() if bitis else "",
    )
