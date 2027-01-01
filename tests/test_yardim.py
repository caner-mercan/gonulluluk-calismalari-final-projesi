"""Eşleşen gönüllünün "Yardımcı olabilirim" bildirimi: kim kullanabilir, ilan sahibi ne görür, gizlilik, migration."""
import json
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import func, select, text

from app.extensions import db
from app.ilan import servis
from app.models import AcilCagri, Bildirim, Kullanici, utcnow
from app.services import eslesen_gonullulere_bildir
from conftest import form_gonder, oturum
from test_veritabani import bos_app  # noqa: F401  (boş veritabanı hazırlayan ortak fixture)

DUGME = ">Yardımcı olabilirim</button>"


def yardim(istemci, cid, islem="bildir"):
    return form_gonder(istemci, f"/ilan/{cid}/yardim", {"islem": islem}, form_sayfasi="/profil")


def sayi(cid):
    db.session.expire_all()
    return servis.yardim_sayilari([cid]).get(cid, 0)


def sayfa(istemci, url):
    return istemci.get(url).get_data(as_text=True)


@pytest.fixture
def ilan(app, kullanici_olustur, cagri_olustur):
    """Yayında bir ilan, sahibi ve eşleşmiş iki gönüllü."""
    sahip = kullanici_olustur(rol="talep_sahibi")
    gonulluler = [kullanici_olustur(ad_soyad=f"Gizli Gönüllü {i}", telefon=f"0555 111 22 3{i}") for i in range(2)]
    c = cagri_olustur(olusturan_id=sahip.kullanici_id)
    eslesen_gonullulere_bildir(c.cagri_id)
    db.session.commit()
    return c.cagri_id, sahip, gonulluler


def test_bildirir_ve_geri_ceker(app, ilan):
    cid, _, (g1, _) = ilan
    s = oturum(app, g1)
    html = sayfa(s, f"/ilan/{cid}")
    assert DUGME in html and "Bildirimimi geri çek" not in html
    r = yardim(s, cid)
    assert r.status_code == 302 and r.headers["Location"].endswith(f"/ilan/{cid}")
    html = sayfa(s, f"/ilan/{cid}")
    assert sayi(cid) == 1 and DUGME not in html and "Bildirimimi geri çek" in html
    yardim(s, cid, "geri_cek")
    assert sayi(cid) == 0 and DUGME in sayfa(s, f"/ilan/{cid}")


def test_tekrar_bildirmek_sayiyi_ve_zamani_degistirmez(app, ilan):
    cid, _, (g1, _) = ilan
    s = oturum(app, g1)
    yardim(s, cid)
    ilk = db.session.scalar(select(func.max(Bildirim.yardim_tarihi)))
    yardim(s, cid)
    assert sayi(cid) == 1 and db.session.scalar(select(func.max(Bildirim.yardim_tarihi))) == ilk


def test_sahibi_yalnizca_sayiyi_gorur(app, ilan):
    cid, sahip, gonulluler = ilan
    o = oturum(app, sahip)
    for url in (f"/ilan/{cid}", "/ilanlarim"):
        assert "Henüz yardımcı olabileceğini bildiren gönüllü yok" in sayfa(o, url)
    for g in gonulluler:
        yardim(oturum(app, g), cid)
    for url in (f"/ilan/{cid}", "/ilanlarim"):
        html = sayfa(o, url)
        assert "2 gönüllü" in html and DUGME not in html
        for g in gonulluler:
            assert g.ad_soyad not in html and g.telefon not in html and g.eposta not in html


def test_sayi_baskalarina_gosterilmez(app, ilan, kullanici_olustur):
    cid, _, (g1, g2) = ilan
    yardim(oturum(app, g1), cid)
    eslesmeyen, yonetici = kullanici_olustur(sehir="Ankara"), kullanici_olustur(rol="yonetici")
    for k in (g1, g2, eslesmeyen, yonetici):
        html = sayfa(oturum(app, k), f"/ilan/{cid}")
        assert "1 gönüllü" not in html and "Kim oldukları" not in html
    assert DUGME not in sayfa(oturum(app, eslesmeyen), f"/ilan/{cid}")


def test_eslesmeyen_ve_sahibi_bildiremez(app, ilan, kullanici_olustur):
    cid, sahip, _ = ilan
    for k in (sahip, kullanici_olustur(sehir="Ankara"), kullanici_olustur(rol="yonetici")):
        assert yardim(oturum(app, k), cid).status_code == 404
    assert sayi(cid) == 0
    assert yardim(oturum(app, sahip), 999999).status_code == 404


def test_girissiz_ve_gecersiz_islem(app, ilan):
    cid, _, (g1, _) = ilan
    s = oturum(app, g1)
    assert yardim(s, cid, "baska").status_code == 400
    assert s.post(f"/ilan/{cid}/yardim", data={"islem": "bildir"}).status_code == 400  # CSRF belirteci yok
    r = form_gonder(app.test_client(), f"/ilan/{cid}/yardim", {"islem": "bildir"}, form_sayfasi="/giris")
    assert r.status_code == 302 and "/giris" in r.headers["Location"]
    assert sayi(cid) == 0


@pytest.mark.parametrize("degisiklik", [
    dict(durum="karsilandi"), dict(durum="iptal"), dict(durum="suresi_doldu"), "sure_gecti",
])
def test_yayinda_olmayan_ilana_bildirilemez_ama_geri_cekilebilir(app, ilan, degisiklik):
    cid, sahip, (g1, g2) = ilan
    yardim(oturum(app, g1), cid)
    c = db.session.get(AcilCagri, cid)
    if degisiklik == "sure_gecti":
        c.olusturma_tarihi, c.son_gecerlilik = utcnow() - timedelta(hours=9), utcnow() - timedelta(hours=1)
    else:
        c.durum = degisiklik["durum"]
    db.session.commit()
    s2 = oturum(app, g2)
    yardim(s2, cid)
    html = sayfa(s2, f"/ilan/{cid}")
    assert sayi(cid) == 1 and "artık yayında değil" in html and DUGME not in html
    assert "gönüllü</strong>" not in sayfa(oturum(app, sahip), "/ilanlarim")
    yardim(oturum(app, g1), cid, "geri_cek")
    assert sayi(cid) == 0


def test_hesap_silinince_veya_kapaninca_sayidan_duser(app, ilan):
    from app.hesap.servis import hesabi_sil

    cid, _, gonulluler = ilan
    for g in gonulluler:
        yardim(oturum(app, g), cid)
    idler = [g.kullanici_id for g in gonulluler]
    db.session.get(Kullanici, idler[0]).aktif_mi = False
    db.session.commit()
    assert sayi(cid) == 1
    hesabi_sil(db.session.get(Kullanici, idler[1]))
    assert sayi(cid) == 0


def test_veri_dokumunde_yer_alir_ve_kvkk_metninde_yazar(app, ilan):
    cid, _, (g1, _) = ilan
    s = oturum(app, g1)
    assert json.loads(sayfa(s, "/hesap/veri-indir"))["bildirimler"][0]["yardim_bildirimi"] is None
    yardim(s, cid)
    assert json.loads(sayfa(s, "/hesap/veri-indir"))["bildirimler"][0]["yardim_bildirimi"]
    assert "Yardımcı olabilirim" in sayfa(app.test_client(), "/kvkk")


def test_migration_dolu_veritabaninda_veri_kaybetmez(bos_app):  # noqa: F811
    from flask_migrate import downgrade, upgrade

    dizin = str(Path(__file__).resolve().parent.parent / "migrations")
    upgrade(directory=dizin, revision="d63e2a9b8f45")
    t = {"t": utcnow(), "s": utcnow() + timedelta(hours=24)}
    for ifade in (
        "INSERT INTO kullanicilar (ad_soyad, eposta, sifre_hash, sehir, kan_grubu, kvkk_onay_tarihi) "
        "VALUES ('A B', 'a@b.test', 'x', 'Bartın', 'A+', :t)",
        "INSERT INTO acil_cagrilar (sehir, kan_grubu, kurum_adi, iletisim, olusturma_tarihi, son_gecerlilik) "
        "VALUES ('Bartın', 'A+', 'Hastane', '0378', :t, :s)",
        "INSERT INTO bildirimler (kullanici_id, cagri_id) SELECT kullanici_id, cagri_id FROM kullanicilar, acil_cagrilar",
        "INSERT INTO bagis_kayitlari (kullanici_id, bagis_tarihi) SELECT kullanici_id, '2026-01-01' FROM kullanicilar",
    ):
        db.session.execute(text(ifade), t)
    db.session.commit()

    def say():
        adlar = ("kullanicilar", "acil_cagrilar", "bildirimler", "bagis_kayitlari")
        sonuc = [db.session.scalar(text(f"SELECT count(*) FROM {ad}")) for ad in adlar]
        db.session.remove()
        return sonuc

    assert say() == [1, 1, 1, 1]
    upgrade(directory=dizin)
    assert say() == [1, 1, 1, 1]
    assert db.session.scalar(select(Bildirim)).yardim_tarihi is None
    db.session.remove()
    downgrade(directory=dizin, revision="d63e2a9b8f45")
    assert say() == [1, 1, 1, 1]
