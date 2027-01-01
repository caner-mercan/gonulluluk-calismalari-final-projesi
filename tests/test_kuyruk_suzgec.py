"""Yönetici onay kuyruğu: şehir / kan grubu süzgeci, süresi az kalan ilan uyarısı, karardan sonra süzgecin korunması."""
import re
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest

from app.extensions import db
from app.models import AcilCagri, utcnow
from conftest import form_gonder, oturum

KUYRUK = "/yonetici/ilanlar"


@pytest.fixture
def yonetici(app, kullanici_olustur):
    return oturum(app, kullanici_olustur(rol="yonetici"))


@pytest.fixture
def bekleyen(cagri_olustur):
    def _olustur(ad, saat=24, **kw):
        return cagri_olustur(kurum_adi=ad, durum="incelemede", son_gecerlilik=utcnow() + timedelta(hours=saat), **kw)
    return _olustur


def _html(istemci, **sorgu):
    r = istemci.get(KUYRUK, query_string=sorgu)
    assert r.status_code == 200
    return r.get_data(as_text=True)


def _kurumlar(html):
    return re.findall(r'</span> · <span class="fw-bold">([^<]+)</span>', html)


def test_sehir_ve_kan_grubu_suzgeci(yonetici, bekleyen):
    bekleyen("Bartin-A", sehir="Bartın", kan_grubu="A+")
    bekleyen("Bartin-0", sehir="Bartın", kan_grubu="0-")
    bekleyen("Duzce-0", sehir="Düzce", kan_grubu="0-")
    assert _kurumlar(_html(yonetici)) == ["Bartin-A", "Bartin-0", "Duzce-0"]
    assert _kurumlar(_html(yonetici, sehir="Bartın")) == ["Bartin-A", "Bartin-0"]
    assert _kurumlar(_html(yonetici, kan_grubu="0-")) == ["Bartin-0", "Duzce-0"]
    html = _html(yonetici, sehir="Düzce", kan_grubu="0-")
    assert _kurumlar(html) == ["Duzce-0"] and "1 ilan</div>" in html
    assert '<option value="Düzce" selected>' in html and '<option value="0-" selected>' in html


def test_suzgec_diger_durumlarda_da_calisir_ve_sekmede_korunur(yonetici, bekleyen, cagri_olustur):
    bekleyen("Bekleyen")
    cagri_olustur(kurum_adi="Yayinda-Bartin")
    cagri_olustur(kurum_adi="Yayinda-Duzce", sehir="Düzce")
    html = _html(yonetici, sehir="Düzce")
    sekme = re.search(r'href="([^"]+)">Aktif</a>', html).group(1).replace("&amp;", "&")
    html = yonetici.get(sekme).get_data(as_text=True)
    assert _kurumlar(html) == ["Yayinda-Duzce"]
    assert '<input type="hidden" name="durum" value="aktif">' in html  # Filtrele'ye basınca sekme değişmez


def test_bos_sonuc_filtreyi_kaldirma_baglantisi(yonetici, bekleyen):
    bekleyen("Bekleyen")
    html = _html(yonetici, sehir="Van")
    assert not _kurumlar(html) and "Bu filtreyle ilan bulunamadı" in html and "Filtreyi kaldır" in html
    assert "Bu durumda ilan yok" in _html(yonetici, durum="iptal")


def test_bozuk_degerler_yok_sayilir(yonetici, bekleyen):
    bekleyen("Gorunur")
    for deger in ("<script>alert(1)</script>", "' OR 1=1 --", "Atlantis"):
        html = _html(yonetici, sehir=deger, kan_grubu=deger, sirala=deger)
        assert _kurumlar(html) == ["Gorunur"] and "<script>alert" not in html


def test_suresi_az_kalan_uyarisi(yonetici, bekleyen, cagri_olustur):
    bekleyen("Uzun", 24)
    html = _html(yonetici)
    assert "saatten az kaldı" not in html and "Süresi az kaldı" not in html
    bekleyen("Kisa", 2)
    bekleyen("Bitmis", -1, olusturma_tarihi=utcnow() - timedelta(hours=7))  # süresi geçen ilan sayılmaz
    cagri_olustur(kurum_adi="Yayinda", son_gecerlilik=utcnow() + timedelta(hours=1))  # yayındaki ilan sayılmaz
    html = _html(yonetici)
    assert "Onay bekleyen 1 ilanın süresinin dolmasına 3 saatten az kaldı" in html
    assert html.count("Süresi az kaldı") == 1 and html.index("Kisa") < html.index("Süresi az kaldı")
    assert "1 sa 59 dk kaldı" in html
    # Başka şehir seçiliyken de uyarı görünür; diğer sekmelerde görünmez
    assert "Onay bekleyen 1 ilanın" in _html(yonetici, sehir="Van")
    html = _html(yonetici, durum="aktif")
    assert "Onay bekleyen 1 ilanın" not in html and "Süresi az kaldı" not in html


def test_suresi_en_yakin_olan_once(yonetici, bekleyen):
    for ad, saat in (("Uzun", 48), ("Kisa", 2), ("Orta", 12)):
        bekleyen(ad, saat)
    assert _kurumlar(_html(yonetici)) == ["Uzun", "Kisa", "Orta"]  # varsayılan değişmedi: ilk gelen önce
    html = _html(yonetici, sirala="sure")
    assert _kurumlar(html) == ["Kisa", "Orta", "Uzun"] and 'aria-current="true"' in html


@pytest.mark.parametrize("islem,ek,durum", [
    ("onayla", {}, "aktif"), ("reddet", {"gerekce": "Kurum bulunamadı"}, "reddedildi"), ("reddet", {"gerekce": "x"}, "incelemede"),
])
def test_karardan_sonra_suzgec_korunur(yonetici, bekleyen, islem, ek, durum):
    c = bekleyen("Karar", sehir="Düzce", kan_grubu="0-")
    suzgec = {"sehir": "Düzce", "kan_grubu": "0-", "sirala": "sure"}
    html = _html(yonetici, **suzgec)
    for ad, deger in suzgec.items():  # hem onay hem red formunda taşınır (sıralama ayrıca filtre formunda)
        assert html.count(f'<input type="hidden" name="{ad}" value="{deger}">') == (3 if ad == "sirala" else 2)
    r = form_gonder(yonetici, f"/yonetici/ilan/{c.cagri_id}/{islem}", {**suzgec, **ek}, form_sayfasi=KUYRUK)
    hedef = urlsplit(r.headers["Location"])
    assert hedef.path == KUYRUK and parse_qs(hedef.query) == {k: [v] for k, v in suzgec.items()}
    assert db.session.get(AcilCagri, c.cagri_id, populate_existing=True).durum == durum


def test_karar_formundaki_bozuk_suzgec_adrese_tasinmaz(yonetici, bekleyen):
    c = bekleyen("Karar")
    r = form_gonder(yonetici, f"/yonetici/ilan/{c.cagri_id}/onayla",
                    {"sehir": "https://kotu.example", "kan_grubu": "X", "sirala": "x"}, form_sayfasi=KUYRUK)
    assert r.headers["Location"] == KUYRUK


def test_sinirdan_fazla_ilan_varsa_belirtilir(yonetici, bekleyen, monkeypatch):
    monkeypatch.setattr("app.admin.routes.KUYRUK_SINIRI", 2)
    for i in range(3):
        bekleyen(f"H{i}")
    html = _html(yonetici)
    assert len(_kurumlar(html)) == 2 and "3 ilan · ilk 2 tanesi gösteriliyor" in html
