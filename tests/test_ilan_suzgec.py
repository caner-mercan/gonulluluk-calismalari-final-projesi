"""Aktif çağrılarda "Bana uygun" süzgeci ve süresi en yakın olanı öne alma."""
import re
from datetime import timedelta

from app.models import utcnow
from conftest import oturum


def _html(istemci, sorgu=""):
    r = istemci.get("/ilanlar" + sorgu)
    assert r.status_code == 200
    return r.get_data(as_text=True)


def _kurumlar(html):
    return re.findall(r'<span class="fw-bold ms-2">([^<]+)</span>', html)


def _dugme(html, metin):
    """Hızlı seçenek düğmesinin (etiket, adres) bilgisi."""
    etiket = re.search(r"<a [^>]*>" + re.escape(metin), html).group(0)
    return etiket, re.search(r'href="([^"]+)"', etiket).group(1).replace("&amp;", "&")


def test_bana_uygun_yalniz_kendi_sehir_ve_kan_grubunu_gosterir(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(kurum_adi="Uyan", sehir="Bartın", kan_grubu="0-")
    cagri_olustur(kurum_adi="Baska-Kan", sehir="Bartın", kan_grubu="A+")
    cagri_olustur(kurum_adi="Baska-Sehir", sehir="Zonguldak", kan_grubu="0-")
    cagri_olustur(kurum_adi="Onaysiz", sehir="Bartın", kan_grubu="0-", durum="incelemede")
    g = oturum(app, kullanici_olustur(sehir="Bartın", kan_grubu="0-", bildirim_izni=False))
    html = _html(g)
    assert len(_kurumlar(html)) == 3 and "Bana uygun (Bartın, 0-)" in html
    etiket, adres = _dugme(html, "Bana uygun")
    assert "aria-current" not in etiket and adres == "/ilanlar?uygun=1"  # kan grubu adrese yazılmaz
    html = _html(g, "?uygun=1")
    assert _kurumlar(html) == ["Uyan"]
    etiket, adres = _dugme(html, "Bana uygun")
    assert "aria-current" in etiket and adres == "/ilanlar"  # yeniden dokununca kapanır


def test_bana_uygun_oturumdaki_uyeye_gore_calisir(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(kurum_adi="Bartin-A", sehir="Bartın", kan_grubu="A+")
    cagri_olustur(kurum_adi="Duzce-B", sehir="Düzce", kan_grubu="B-")
    a = oturum(app, kullanici_olustur(sehir="Bartın", kan_grubu="A+"))
    b = oturum(app, kullanici_olustur(sehir="Düzce", kan_grubu="B-"))
    assert _kurumlar(_html(a, "?uygun=1")) == ["Bartin-A"]
    assert _kurumlar(_html(b, "?uygun=1")) == ["Duzce-B"]


def test_bana_uygun_bos_ise_aciklama_ve_tum_cagrilar_baglantisi(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(kurum_adi="Baska", sehir="Zonguldak", kan_grubu="0-")
    html = _html(oturum(app, kullanici_olustur()), "?uygun=1")
    assert not _kurumlar(html)
    assert "aynı aktif çağrı yok" in html and "Tüm çağrıları gör" in html


def test_suresi_en_yakin_olan_once(app, kullanici_olustur, cagri_olustur):
    simdi = utcnow()
    for ad, once, saat in (("Uzun", 1, 48), ("Kisa", 5, 2), ("Orta", 3, 12), ("Bitmis", 9, -1)):
        cagri_olustur(kurum_adi=ad, olusturma_tarihi=simdi - timedelta(hours=once), son_gecerlilik=simdi + timedelta(hours=saat))
    g = oturum(app, kullanici_olustur())
    assert _kurumlar(_html(g)) == ["Uzun", "Orta", "Kisa"]  # varsayılan değişmedi: en yeni önce
    html = _html(g, "?sirala=sure")
    assert _kurumlar(html) == ["Kisa", "Orta", "Uzun"]
    etiket, adres = _dugme(html, "Süresi en yakın olan önce")
    assert "aria-current" in etiket and adres == "/ilanlar"


def test_siralama_ve_suzgec_birlikte_korunur(app, kullanici_olustur, cagri_olustur):
    g = oturum(app, kullanici_olustur())
    html = _html(g, "?uygun=1")
    assert _dugme(html, "Süresi en yakın olan önce")[1] == "/ilanlar?sirala=sure&uygun=1"
    html = _html(g, "?sirala=sure")
    assert _dugme(html, "Bana uygun")[1] == "/ilanlar?uygun=1&sirala=sure"
    assert '<input type="hidden" name="sirala" value="sure">' in html  # Filtrele'ye basınca sıralama kaybolmaz
    # Elle seçilen şehir, sıralama düğmesine basınca kaybolmaz
    adres = _dugme(_html(g, "?sehir=Zonguldak"), "Süresi en yakın olan önce")[1]
    assert '<option value="Zonguldak" selected>' in g.get(adres).get_data(as_text=True)


def test_sayfalama_suzgec_ve_siralamayi_korur(app, kullanici_olustur, cagri_olustur):
    simdi = utcnow()
    for i in range(23):
        cagri_olustur(kurum_adi=f"H-{i:02d}", son_gecerlilik=simdi + timedelta(hours=30 - i))
    cagri_olustur(kurum_adi="Baska", sehir="Düzce", son_gecerlilik=simdi + timedelta(minutes=30))
    g = oturum(app, kullanici_olustur())
    html = _html(g, "?uygun=1&sirala=sure")
    ilk = _kurumlar(html)
    sonraki = re.search(r'href="([^"]+)">Sonraki', html).group(1).replace("&amp;", "&")
    assert ilk + _kurumlar(g.get(sonraki).get_data(as_text=True)) == [f"H-{i:02d}" for i in reversed(range(23))]


def test_bozuk_degerler_yok_sayilir(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(kurum_adi="Gorunur", sehir="Düzce")
    g = oturum(app, kullanici_olustur())
    for sorgu in ("?uygun=0", "?uygun=<script>", "?sirala=' OR 1=1", "?sirala=<script>alert(1)</script>"):
        html = _html(g, sorgu)
        assert _kurumlar(html) == ["Gorunur"] and "<script>alert" not in html, sorgu
