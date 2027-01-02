"""Herkese açık istatistik sayfası: doğru toplamlar, küçük grupların ve kesin sayıların gizli kalması."""
import re

import pytest

from app.extensions import db
from app.istatistik import yuvarla
from app.models import YoneticiLog
from conftest import form_gonder, oturum

ADRES = "/istatistikler"
AZ = "5'ten az"


def _html(istemci):
    r = istemci.get(ADRES)
    assert r.status_code == 200
    return r.get_data(as_text=True)


def _satirlar(html):
    """{satır adı: (üye, ilan)} — ekranda yazdığı gibi."""
    temiz = html.replace("&#39;", "'")
    bulunan = re.findall(r'<tr><th scope="row">(?:<span[^>]*>)?([^<]+)(?:</span>)?</th><td[^>]*>(.*?)</td><td[^>]*>(.*?)</td></tr>', temiz)
    return {ad: tuple(re.sub(r"<[^>]+>", "", h) for h in (uye, ilan)) for ad, uye, ilan in bulunan}


def _kpi(html):
    return dict(re.findall(r'<div class="baslik">([^<]+)</div>\s*<div class="deger">(\d+)', html))


@pytest.mark.parametrize("sayi,beklenen", [(0, None), (1, None), (4, None), (5, 5), (9, 5), (10, 10), (14, 10), (101, 100)])
def test_yuvarlama(sayi, beklenen):
    assert yuvarla(sayi) == beklenen


def test_bos_veritabaninda_acilir_ve_altta_baglantisi_var(client):
    html = _html(client)
    assert set(_kpi(html).values()) == {"0"} and "ulaşan şehir yok" in html
    satirlar = _satirlar(html)
    assert len(satirlar) == 8 and set(satirlar.values()) == {(AZ, AZ)}
    assert f'href="{ADRES}"' in client.get("/").get_data(as_text=True)


def test_bes_kisiden_az_grup_gosterilmez(client, kullanici_olustur):
    for _ in range(4):
        kullanici_olustur(kan_grubu="0-", sehir="Düzce")
    html = _html(client)
    assert _satirlar(html)["0-"] == (AZ, AZ) and "Düzce" not in html
    kullanici_olustur(kan_grubu="0-", sehir="Düzce")
    satirlar = _satirlar(_html(client))
    assert satirlar["0-"] == ("5+", AZ) and satirlar["Düzce"] == ("5+", AZ)


def test_yeni_uye_katilinca_kan_grubu_anlasilmaz(client, kullanici_olustur):
    for _ in range(6):
        kullanici_olustur(kan_grubu="B-")
    once = _html(client)
    kullanici_olustur(kan_grubu="B-")
    sonra = _html(client)
    assert _kpi(once)["Kayıtlı üye"] == "6" and _kpi(sonra)["Kayıtlı üye"] == "7"
    assert _satirlar(once) == _satirlar(sonra)


def test_yonetici_ve_kapali_hesap_sayilmaz(client, kullanici_olustur):
    for _ in range(4):
        kullanici_olustur()
    kullanici_olustur(rol="yonetici")
    kullanici_olustur(aktif_mi=False)
    html = _html(client)
    assert _kpi(html)["Kayıtlı üye"] == "4" and _satirlar(html)["A+"][0] == AZ


def test_yayinlanan_ilan_sayisi(client, app, kullanici_olustur, cagri_olustur):
    yonetici = kullanici_olustur(rol="yonetici")
    for durum in ("incelemede", "reddedildi", "iptal", "suresi_doldu"):  # hiç yayınlanmadı
        cagri_olustur(durum=durum)
    for durum in ("aktif", "karsilandi", "suresi_doldu", "iptal"):  # onaylanıp yayınlandı
        c = cagri_olustur(durum=durum)
        db.session.add(YoneticiLog(yonetici_id=yonetici.kullanici_id, hedef_cagri_id=c.cagri_id, islem_turu="ONAYLA"))
    db.session.commit()
    html = _html(client)
    kpi = _kpi(html)
    assert (kpi["Aktif çağrı"], kpi["Yayınlanan çağrı"], kpi["Karşılanan çağrı"]) == ("1", "4", "1")
    assert _satirlar(html)["A+"] == (AZ, AZ)
    bekleyen = cagri_olustur(durum="incelemede")
    form_gonder(oturum(app, yonetici), f"/yonetici/ilan/{bekleyen.cagri_id}/onayla", {}, form_sayfasi="/yonetici/ilanlar")
    html = _html(client)
    assert _kpi(html)["Yayınlanan çağrı"] == "5" and _satirlar(html)["A+"] == (AZ, "5+")


def test_sehirler_cok_olandan_aza_siralanir(client, kullanici_olustur, cagri_olustur):
    for sehir, adet in (("Ankara", 5), ("Bartın", 10), ("Van", 2)):
        for _ in range(adet):
            kullanici_olustur(sehir=sehir)
    for _ in range(5):
        cagri_olustur(sehir="Van")
    sehirler = [ad for ad in _satirlar(_html(client)) if ad in ("Ankara", "Bartın", "Van")]
    assert sehirler == ["Bartın", "Ankara", "Van"]


def test_kisisel_veri_ve_satir_ici_betik_yok(client, kullanici_olustur, cagri_olustur):
    for _ in range(6):
        k = kullanici_olustur(ad_soyad="Gizli Kişi", telefon="0555 111 22 33")
        cagri_olustur(olusturan_id=k.kullanici_id, kurum_adi="Gizli Hastane", iletisim="0378 999 99 99")
    html = _html(client)
    for gizli in ("Gizli Kişi", "Gizli Hastane", "0555", "0378", "ornek.test"):
        assert gizli not in html
    assert not re.search(r"<script(?![^>]*\bsrc=)|\sstyle=|\son\w+=", html)


def test_kvkk_metninde_yazar(client):
    assert "İstatistikler sayfasında yalnızca toplam sayıları" in client.get("/kvkk").get_data(as_text=True)
