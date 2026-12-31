"""Onay bekleyen ilanı düzenleme, durum açıklamaları ve düzenlenen ilanın görülmeden onaylanamaması."""
import re
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from app.extensions import db
from app.ilan import servis
from app.models import AcilCagri, Bildirim, YoneticiLog, utcnow
from app.sabitler import CAGRI_DURUMLARI, DURUM_ACIKLAMALARI
from conftest import ILAN_VERISI, form_gonder, oturum


def getir(cid):
    db.session.expire_all()
    return db.session.get(AcilCagri, cid)


def duzenle(istemci, cid, form_sayfasi=None, **degisiklik):
    veri = {k: v for k, v in {**ILAN_VERISI, **degisiklik}.items() if v is not None}
    return form_gonder(istemci, f"/ilan/{cid}/duzenle", veri, form_sayfasi=form_sayfasi)


@pytest.fixture
def bekleyen(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi")
    simdi = utcnow()
    c = cagri_olustur(durum="incelemede", olusturan_id=sahip.kullanici_id, aciklama="eski açıklama",
                      olusturma_tarihi=simdi - timedelta(hours=8), son_gecerlilik=simdi + timedelta(hours=16))
    return oturum(app, sahip), c.cagri_id, sahip


def test_form_mevcut_bilgilerle_dolu_gelir(bekleyen):
    s, cid, _ = bekleyen
    html = s.get(f"/ilan/{cid}/duzenle").get_data(as_text=True)
    assert "İlanı düzenle" in html and "Değişiklikleri Kaydet" in html and "eski açıklama" in html
    assert 'value="Bartın Devlet Hastanesi"' in html
    assert re.search(r'<option selected value="24">', html)
    assert "ilk gönderdiğin andan" in html


def test_sahibi_bekleyen_ilani_duzenler(bekleyen):
    s, cid, sahip = bekleyen
    ilk = getir(cid).olusturma_tarihi
    r = duzenle(s, cid, kurum_adi="Yeni Hastane", sehir="Ankara", kan_grubu="0-", iletisim="0312 000 00 00",
                aciklama="yeni açıklama", gecerlilik_saat="48")
    assert r.status_code == 302 and r.headers["Location"].endswith("/ilanlarim")
    c = getir(cid)
    assert (c.kurum_adi, c.sehir, c.kan_grubu, c.iletisim, c.aciklama) == (
        "Yeni Hastane", "Ankara", "0-", "0312 000 00 00", "yeni açıklama")
    assert c.durum == "incelemede" and c.olusturan_id == sahip.kullanici_id
    assert c.olusturma_tarihi == ilk and c.son_gecerlilik == ilk + timedelta(hours=48)  # süre baştan başlamaz
    assert db.session.scalar(select(func.count()).select_from(AcilCagri)) == 1


@pytest.mark.parametrize("degisiklik", [
    dict(onay=None), dict(kurum_adi=""), dict(kan_grubu="Z+"), dict(iletisim="abc!!"), dict(gecerlilik_saat="100"),
    dict(gecerlilik_saat="6"),  # ilan 8 saat önce gönderildi: 6 saat çoktan doldu
    dict(aciklama="TC 12345678901"), dict(aciklama="Ara: 0555 111 22 33"),
])
def test_gecersiz_duzenleme_kaydedilmez(bekleyen, degisiklik):
    s, cid, _ = bekleyen
    assert duzenle(s, cid, **degisiklik).status_code == 400
    c = getir(cid)
    assert c.aciklama == "eski açıklama" and c.kurum_adi == "Bartın Devlet Hastanesi"


def test_baskasi_ve_yonetici_duzenleyemez(app, bekleyen, kullanici_olustur):
    _, cid, _ = bekleyen
    for rol in ("gonullu", "talep_sahibi", "yonetici"):
        assert duzenle(oturum(app, kullanici_olustur(rol=rol)), cid, form_sayfasi="/profil", kurum_adi="Ele geçti").status_code == 404
    assert getir(cid).kurum_adi == "Bartın Devlet Hastanesi"


@pytest.mark.parametrize("durum", [d for d in CAGRI_DURUMLARI if d != "incelemede"])
def test_incelemede_olmayan_ilan_duzenlenemez(app, kullanici_olustur, cagri_olustur, durum):
    k = kullanici_olustur()
    c = cagri_olustur(durum=durum, olusturan_id=k.kullanici_id)
    s = oturum(app, k)
    assert duzenle(s, c.cagri_id, form_sayfasi="/profil", kurum_adi="Onaysız Metin").status_code == 302
    assert getir(c.cagri_id).kurum_adi == "Bartın Devlet Hastanesi"
    html = s.get("/ilanlarim").get_data(as_text=True)
    assert "düzenlenemez" in html and "/duzenle" not in html


def test_suresi_gecen_bekleyen_ilan_duzenlenemez(app, kullanici_olustur, cagri_olustur):
    k, simdi = kullanici_olustur(), utcnow()
    c = cagri_olustur(durum="incelemede", olusturan_id=k.kullanici_id,
                      olusturma_tarihi=simdi - timedelta(hours=30), son_gecerlilik=simdi - timedelta(hours=6))
    s = oturum(app, k)
    assert duzenle(s, c.cagri_id, form_sayfasi="/profil", gecerlilik_saat="72").status_code == 302
    assert getir(c.cagri_id).son_gecerlilik < utcnow()
    html = s.get("/ilanlarim").get_data(as_text=True)
    assert DURUM_ACIKLAMALARI["suresi_doldu"] in html and DURUM_ACIKLAMALARI["incelemede"] not in html


def test_duzenlemede_mukerrer_denetimi_kendini_saymaz(bekleyen, cagri_olustur):
    s, cid, sahip = bekleyen
    cagri_olustur(kurum_adi="Diğer Hastane", olusturan_id=sahip.kullanici_id)
    assert duzenle(s, cid, aciklama="yalnızca açıklama değişti").status_code == 302
    r = duzenle(s, cid, kurum_adi="Diğer Hastane")
    assert r.status_code == 400 and "zaten açık bir ilanın var" in r.get_data(as_text=True)


def test_uc_acik_ilani_olan_da_duzenleyebilir(bekleyen, cagri_olustur):
    s, cid, sahip = bekleyen
    for i in range(2):
        cagri_olustur(kurum_adi=f"Hastane {i}", olusturan_id=sahip.kullanici_id)
    assert duzenle(s, cid, kurum_adi="Düzeltilmiş Ad").status_code == 302


def test_onay_araya_girerse_duzenleme_uygulanmaz(app, bekleyen):
    """Form açıkken yönetici onaylarsa, onaysız metin yayına çıkamaz."""
    _, cid, sahip = bekleyen
    c = getir(cid)
    assert c.durum == "incelemede"
    tablo = AcilCagri.__table__
    db.session.execute(update(tablo).where(tablo.c.cagri_id == cid).values(durum="aktif"))
    with pytest.raises(servis.GecisHatasi):
        servis.duzenle(c, sahip, sehir="Bartın", kan_grubu="A+", kurum_adi="Onaysız", iletisim="0378 000 00 00",
                       aciklama="", gecerlilik_saat=24)
    assert getir(cid).kurum_adi == "Bartın Devlet Hastanesi"


# ---------- yönetici yalnızca gördüğü içeriği onaylar ----------
@pytest.mark.parametrize("islem", ["onayla", "reddet"])
def test_yonetici_gormedigi_duzenlemeyi_isleyemez(app, bekleyen, kullanici_olustur, islem):
    s, cid, _ = bekleyen
    kullanici_olustur()  # eşleşebilecek gönüllü
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    html = y.get("/yonetici/ilanlar").get_data(as_text=True)
    iz = re.search(r'name="iz" value="([0-9a-f]{16})"', html).group(1)
    assert duzenle(s, cid, aciklama="yönetici bunu görmedi").status_code == 302

    url, veri = f"/yonetici/ilan/{cid}/{islem}", {"gerekce": "yeterince uzun gerekçe"}
    for eski in (iz, ""):  # eski ekran ya da alanı eksik istek
        r = form_gonder(y, url, {**veri, "iz": eski}, form_sayfasi="/yonetici/ilanlar", follow_redirects=True)
        assert "sen incelerken düzenlenmiş" in r.get_data(as_text=True)
    assert getir(cid).durum == "incelemede"
    assert db.session.scalar(select(func.count()).select_from(Bildirim)) == 0
    assert db.session.scalar(select(func.count()).select_from(YoneticiLog)) == 0

    yeni = re.search(r'name="iz" value="([0-9a-f]{16})"', y.get("/yonetici/ilanlar").get_data(as_text=True)).group(1)
    assert yeni != iz
    form_gonder(y, url, {**veri, "iz": yeni}, form_sayfasi="/yonetici/ilanlar")
    assert getir(cid).durum == ("aktif" if islem == "onayla" else "reddedildi")


@pytest.mark.parametrize("alan,deger", [("aciklama", "araya giren metin"), ("aciklama", None), ("iletisim", "0555 000 00 00")])
def test_onay_aninda_araya_giren_duzenleme_yakalanir(app, bekleyen, kullanici_olustur, alan, deger):
    """İz denetiminden sonra, UPDATE'ten hemen önce yapılan değişiklik de onayı durdurur."""
    _, cid, _ = bekleyen
    yon = kullanici_olustur(rol="yonetici")
    c = getir(cid)
    iz = c.icerik_izi()
    tablo = AcilCagri.__table__
    db.session.execute(update(tablo).where(tablo.c.cagri_id == cid).values({alan: deger}))
    with pytest.raises(servis.GecisHatasi, match="başka bir işlemle"):
        servis.onayla(c, yon, iz)
    assert getir(cid).durum == "incelemede"


def test_sehir_duzenlenince_eslesme_yeni_sehre_gore(app, bekleyen, kullanici_olustur):
    s, cid, _ = bekleyen
    kullanici_olustur(sehir="Bartın")
    ankarali = kullanici_olustur(sehir="Ankara")
    duzenle(s, cid, sehir="Ankara")
    y = oturum(app, kullanici_olustur(rol="yonetici", sehir="İzmir"))
    form_gonder(y, f"/yonetici/ilan/{cid}/onayla", {}, form_sayfasi="/yonetici/ilanlar")
    assert list(db.session.scalars(select(Bildirim.kullanici_id))) == [ankarali.kullanici_id]


# ---------- durum açıklamaları ----------
def test_her_durumun_aciklamasi_var():
    assert set(DURUM_ACIKLAMALARI) == set(CAGRI_DURUMLARI)


@pytest.mark.parametrize("durum", CAGRI_DURUMLARI)
def test_durum_aciklamasi_ilanlarim_ve_detayda_yalniz_sahibine(app, kullanici_olustur, cagri_olustur, durum):
    k = kullanici_olustur()
    c = cagri_olustur(durum=durum, olusturan_id=k.kullanici_id)
    s = oturum(app, k)
    for url in ("/ilanlarim", f"/ilan/{c.cagri_id}"):
        html = s.get(url).get_data(as_text=True)
        assert DURUM_ACIKLAMALARI[durum] in html
        assert (f"/ilan/{c.cagri_id}/duzenle" in html) == (durum == "incelemede")
    yonetici = oturum(app, kullanici_olustur(rol="yonetici")).get(f"/ilan/{c.cagri_id}").get_data(as_text=True)
    assert DURUM_ACIKLAMALARI[durum] not in yonetici and "/duzenle" not in yonetici


def test_ilan_formu_onay_surecini_anlatir(app, kullanici_olustur):
    html = oturum(app, kullanici_olustur()).get("/ilan/yeni").get_data(as_text=True)
    assert "İlanı gönderince ne olur?" in html and "Yönetici onayı bekler" in html
