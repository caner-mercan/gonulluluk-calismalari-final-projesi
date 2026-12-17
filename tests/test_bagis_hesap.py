"""Faz 5: bağış kaydı ve sayaç, hesap/veri silme, veri indirme."""
import json

import pytest
import time
from datetime import timedelta

from sqlalchemy import func, select

from app.extensions import db
from app.models import AcilCagri, BagisKaydi, Bildirim, Kullanici, YoneticiLog
from app.zaman import bugun
from conftest import PAROLA, form_gonder, giris_yap, oturum


def bagis_ekle(istemci, tarih, **ek):
    return form_gonder(istemci, "/bagis", {"bagis_tarihi": tarih.isoformat() if hasattr(tarih, "isoformat") else tarih, **ek})


def say(model):
    db.session.expire_all()
    return db.session.scalar(select(func.count()).select_from(model))


# ---------- bağış kaydı (UC-05, F-07, F-08) ----------
def test_bagis_eklenir_ve_listede_gorunur(app, kullanici_olustur):
    k = kullanici_olustur()
    s = oturum(app, k)
    r = bagis_ekle(s, bugun() - timedelta(days=40), bagis_noktasi="Kızılay Bartın", aciklama_notu="ilk bağışım")
    assert r.status_code == 302
    html = s.get("/bagis").get_data(as_text=True)
    assert "Kızılay Bartın" in html and "ilk bağışım" in html and "Kayıtlar (1)" in html
    kayit = db.session.scalar(select(BagisKaydi))
    assert kayit.kullanici_id == k.kullanici_id and kayit.bagis_tarihi == bugun() - timedelta(days=40)


def test_gelecek_tarihli_bagis_reddedilir(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    r = bagis_ekle(s, bugun() + timedelta(days=1))
    assert r.status_code == 400 and "Gelecek tarihli bağış kaydedilemez" in r.get_data(as_text=True)
    assert say(BagisKaydi) == 0
    assert bagis_ekle(s, bugun()).status_code == 302  # bugün geçerli
    assert say(BagisKaydi) == 1


def test_gecersiz_bagis_verileri_reddedilir(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    for tarih in ("", "abc", "2026-13-45", "31.12.2025", "1949-12-31", "' OR 1=1 --"):
        assert bagis_ekle(s, tarih).status_code == 400, tarih
    assert bagis_ekle(s, bugun(), bagis_noktasi="x" * 151).status_code == 400
    assert bagis_ekle(s, bugun(), aciklama_notu="x" * 256).status_code == 400
    assert say(BagisKaydi) == 0


def test_sayac_son_bagistan_gecen_gunu_gosterir(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    bagis_ekle(s, bugun() - timedelta(days=200))
    bagis_ekle(s, bugun() - timedelta(days=105))   # en yeni
    bagis_ekle(s, bugun() - timedelta(days=400))
    html = s.get("/bagis").get_data(as_text=True)
    assert 'aria-label="Son bağıştan bu yana 105 gün geçti"' in html
    assert "105 Gün" in s.get("/panel").get_data(as_text=True)


def test_sayac_tibbi_uygunluk_ifadesi_icermez(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    bagis_ekle(s, bugun() - timedelta(days=400))
    for url in ("/bagis", "/panel"):
        import re
        html = re.sub(r"<[^>]+>", "", s.get(url).get_data(as_text=True)).lower()
        for yasak in ("uygunsunuz", "uygunsun", "bağış yapabilirsiniz", "bağış yapabilirsin", "bağışa hazır", "bekleme süresi doldu"):
            assert yasak not in html, (url, yasak)
        assert "kan merkezi belirler" in html


def test_sayac_bos_durum(app, kullanici_olustur):
    html = oturum(app, kullanici_olustur()).get("/bagis").get_data(as_text=True)
    assert "Henüz bağış kaydın yok" in html and "kd-halka" not in html


def test_bagis_yalniz_sahibine_gorunur_ve_silinir(app, kullanici_olustur):
    a, b = kullanici_olustur(), kullanici_olustur()
    sa, sb = oturum(app, a), oturum(app, b)
    bagis_ekle(sa, bugun() - timedelta(days=3), bagis_noktasi="A-nokta")
    bagis_ekle(sb, bugun() - timedelta(days=4), bagis_noktasi="B-nokta")
    assert "A-nokta" in sa.get("/bagis").get_data(as_text=True)
    assert "B-nokta" not in sa.get("/bagis").get_data(as_text=True)
    a_kaydi = db.session.scalar(select(BagisKaydi).where(BagisKaydi.kullanici_id == a.kullanici_id))
    assert form_gonder(sb, f"/bagis/{a_kaydi.bagis_id}/sil", {}, form_sayfasi="/bagis").status_code == 403
    assert say(BagisKaydi) == 2
    assert form_gonder(sa, f"/bagis/{a_kaydi.bagis_id}/sil", {}, form_sayfasi="/bagis").status_code == 302
    assert say(BagisKaydi) == 1
    assert form_gonder(sa, "/bagis/999999/sil", {}, form_sayfasi="/bagis").status_code == 404


def test_gecmis_tarihli_kayit_silinince_sayac_guncellenir(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    bagis_ekle(s, bugun() - timedelta(days=10))
    bagis_ekle(s, bugun() - timedelta(days=50))
    yeni = db.session.scalar(select(BagisKaydi).order_by(BagisKaydi.bagis_tarihi.desc()))
    form_gonder(s, f"/bagis/{yeni.bagis_id}/sil", {}, form_sayfasi="/bagis")
    assert "50 Gün" in s.get("/panel").get_data(as_text=True)


def test_bagis_sayfasi_girise_bagli(app):
    assert app.test_client().get("/bagis").status_code == 302
    assert app.test_client().post("/bagis").status_code in (302, 400)


# ---------- hesap ve veri silme (UC-11, F-10) ----------
def hesap_sil(istemci, parola=PAROLA, onay="SIL"):
    r1 = form_gonder(istemci, "/hesap/sil", {"sifre": parola}, form_sayfasi="/hesap/sil")
    if r1.status_code != 200:
        return r1, None
    r2 = form_gonder(istemci, "/hesap/sil/onay", {"onay_metni": onay}, form_sayfasi="/profil")
    return r1, r2


def test_yanlis_parola_ile_silme_baslamaz(app, kullanici_olustur):
    k = kullanici_olustur()
    s = oturum(app, k)
    r1, r2 = hesap_sil(s, parola="YanlisParola9")
    assert r1.status_code == 401 and r2 is None
    assert say(Kullanici) == 1


def test_parola_dogru_ama_son_onay_yoksa_silinmez(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    r1, r2 = hesap_sil(s, onay="")
    assert r1.status_code == 200 and "Son onay" in r1.get_data(as_text=True)
    assert r2.status_code == 400 and say(Kullanici) == 1
    r1, r2 = hesap_sil(s, onay="evet sil lütfen")
    assert r2.status_code == 400 and say(Kullanici) == 1


def test_birinci_adim_atlanarak_silinemez(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    r = form_gonder(s, "/hesap/sil/onay", {"onay_metni": "SIL"}, form_sayfasi="/profil")
    assert r.status_code == 302 and "/hesap/sil" in r.headers["Location"] and say(Kullanici) == 1


def test_dogrulama_suresi_dolunca_silinemez(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    form_gonder(s, "/hesap/sil", {"sifre": PAROLA}, form_sayfasi="/hesap/sil")
    with s.session_transaction() as oturum_:
        oturum_["silme_dogrulandi"] = int(time.time()) - 301
    r = form_gonder(s, "/hesap/sil/onay", {"onay_metni": "SIL"}, form_sayfasi="/profil")
    assert r.status_code == 302 and say(Kullanici) == 1


def test_silme_get_istekleriyle_tetiklenemez(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    assert s.get("/hesap/sil/onay").status_code == 405 and say(Kullanici) == 1


def test_gonullu_hesabi_ve_baglantili_veriler_silinir(app, kullanici_olustur, cagri_olustur):
    silinecek, kalan = kullanici_olustur(eposta="gidecek@ornek.test"), kullanici_olustur(eposta="kalacak@ornek.test")
    c = cagri_olustur()
    db.session.add_all([
        Bildirim(kullanici_id=silinecek.kullanici_id, cagri_id=c.cagri_id),
        Bildirim(kullanici_id=kalan.kullanici_id, cagri_id=c.cagri_id),
        BagisKaydi(kullanici_id=silinecek.kullanici_id, bagis_tarihi=bugun()),
        BagisKaydi(kullanici_id=kalan.kullanici_id, bagis_tarihi=bugun()),
    ])
    db.session.commit()
    kalan_id = kalan.kullanici_id
    s = oturum(app, silinecek)
    r1, r2 = hesap_sil(s)
    assert r2.status_code == 302 and r2.headers["Location"].endswith("/")
    db.session.expire_all()
    assert db.session.scalar(select(Kullanici).where(Kullanici.eposta == "gidecek@ornek.test")) is None
    assert say(Kullanici) == 1 and say(Bildirim) == 1 and say(BagisKaydi) == 1   # yalnızca kalan kişinin verisi
    assert db.session.scalar(select(Bildirim.kullanici_id)) == kalan_id
    assert s.get("/panel").status_code == 302          # oturum kapandı
    assert giris_yap(app.test_client(), "gidecek@ornek.test").status_code == 401   # giriş yapılamaz


def test_talep_sahibinin_ilani_anonim_kalir(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi")
    acik = cagri_olustur(olusturan_id=sahip.kullanici_id, iletisim="0555 999 88 77", aciklama="Mehmet Bey için", durum="aktif")
    bekleyen = cagri_olustur(olusturan_id=sahip.kullanici_id, durum="incelemede", kurum_adi="Bekleyen")
    kapali = cagri_olustur(olusturan_id=sahip.kullanici_id, durum="karsilandi", kurum_adi="Kapanmış", iletisim="0555 111 11 11")
    idler = (acik.cagri_id, bekleyen.cagri_id, kapali.cagri_id)
    s = oturum(app, sahip)
    hesap_sil(s)
    db.session.expire_all()
    for cid in idler:
        c = db.session.get(AcilCagri, cid)
        assert c is not None                      # ilan kaydı duruyor
        assert c.olusturan_id is None             # sahibi bağlı değil
        assert c.iletisim == "[silindi]" and c.aciklama is None   # kişisel veri yok
    assert db.session.get(AcilCagri, idler[0]).durum == "iptal"        # yayındaki ilan kapatıldı
    assert db.session.get(AcilCagri, idler[1]).durum == "iptal"
    assert db.session.get(AcilCagri, idler[2]).durum == "karsilandi"   # geçmiş durum korunur
    html = oturum(app, kullanici_olustur(rol="yonetici")).get(f"/ilan/{idler[0]}").get_data(as_text=True)
    assert "0555 999 88 77" not in html and "Mehmet Bey" not in html


def test_silinen_hesabin_e_postasiyla_yeniden_kayit_olunabilir(app, kullanici_olustur):
    k = kullanici_olustur(eposta="donen@ornek.test")
    hesap_sil(oturum(app, k))
    r = form_gonder(app.test_client(), "/kayit", dict(
        ad_soyad="Dönen Kişi", eposta="donen@ornek.test", sifre=PAROLA, sifre_tekrar=PAROLA, sehir="Bartın",
        kan_grubu="A+", rol="gonullu", kvkk_onay="y"))
    assert r.status_code == 302


def test_yonetici_hesabi_bu_ekrandan_silinemez(app, kullanici_olustur):
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    assert y.get("/hesap/sil").status_code == 403
    assert form_gonder(y, "/hesap/sil", {"sifre": PAROLA}, form_sayfasi="/profil").status_code == 403
    assert say(Kullanici) == 1


def test_silme_sayfalari_girise_bagli_ve_csrf_korumali(app, kullanici_olustur):
    assert app.test_client().get("/hesap/sil").status_code == 302
    s = oturum(app, kullanici_olustur())
    assert s.post("/hesap/sil", data={"sifre": PAROLA}).status_code == 400            # CSRF yok
    assert s.post("/hesap/sil/onay", data={"onay_metni": "SIL"}).status_code == 400
    assert say(Kullanici) == 1


def test_turkce_onay_yazimlari_kabul_edilir(app, kullanici_olustur):
    for yazim in ("SİL", "sil", " Sil ", "SIL"):
        k = kullanici_olustur()
        hesap_sil(oturum(app, k), onay=yazim)
        db.session.expire_all()
        assert db.session.get(Kullanici, k.kullanici_id) is None, yazim


def test_silinen_kullanici_baska_kullanicilarin_ilan_bildirimlerini_bozmaz(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi", kan_grubu="0-")
    gonullu = kullanici_olustur()
    c = cagri_olustur(olusturan_id=sahip.kullanici_id, durum="incelemede")
    cid = c.cagri_id
    sahip_oturum, yonetici_oturum = oturum(app, sahip), oturum(app, kullanici_olustur(rol="yonetici"))
    gonullu_oturum = oturum(app, gonullu)
    form_gonder(yonetici_oturum, f"/yonetici/ilan/{cid}/onayla", {}, form_sayfasi="/yonetici")
    hesap_sil(sahip_oturum)
    html = gonullu_oturum.get("/bildirimler").get_data(as_text=True)
    assert "Bartın Devlet Hastanesi" in html and "İptal edildi" in html


# ---------- veri indirme (KVKK erişim / taşınabilirlik) ----------
def test_veri_indir_kendi_verilerini_json_verir(app, kullanici_olustur, cagri_olustur):
    k = kullanici_olustur(eposta="ben@ornek.test", telefon="0555 000 00 01")
    diger = kullanici_olustur(eposta="baskasi@ornek.test")
    db.session.add_all([
        BagisKaydi(kullanici_id=k.kullanici_id, bagis_tarihi=bugun(), bagis_noktasi="Benim noktam"),
        BagisKaydi(kullanici_id=diger.kullanici_id, bagis_tarihi=bugun(), bagis_noktasi="Başkasının noktası"),
    ])
    db.session.commit()
    r = oturum(app, k).get("/hesap/veri-indir")
    assert r.status_code == 200 and "attachment" in r.headers["Content-Disposition"]
    veri = json.loads(r.get_data(as_text=True))
    assert veri["profil"]["eposta"] == "ben@ornek.test" and veri["profil"]["telefon"] == "0555 000 00 01"
    assert [b["nokta"] for b in veri["bagis_kayitlari"]] == ["Benim noktam"]
    govde = r.get_data(as_text=True)
    assert "sifre" not in govde.lower() and "pbkdf2" not in govde and "baskasi@ornek.test" not in govde
    assert app.test_client().get("/hesap/veri-indir").status_code == 302


def test_profil_sayfasi_veri_haklari_baglantilari(app, kullanici_olustur):
    html = oturum(app, kullanici_olustur()).get("/profil").get_data(as_text=True)
    assert "Verilerimi indir" in html and "Hesabımı sil" in html
    assert "Hesabımı sil" not in oturum(app, kullanici_olustur(rol="yonetici")).get("/profil").get_data(as_text=True)


def test_silme_hata_verirse_hicbir_sey_silinmez(app, kullanici_olustur, cagri_olustur, monkeypatch):
    from app.hesap import servis

    sahip = kullanici_olustur(rol="talep_sahibi")
    c = cagri_olustur(olusturan_id=sahip.kullanici_id, iletisim="0555 222 33 44")
    uid, cid = sahip.kullanici_id, c.cagri_id
    gercek = db.session.commit
    sayac = {"n": 0}

    def bozuk_commit():
        sayac["n"] += 1
        raise RuntimeError("disk dolu")

    monkeypatch.setattr(db.session, "commit", bozuk_commit)
    with pytest.raises(RuntimeError):
        servis.hesabi_sil(db.session.get(Kullanici, uid))
    monkeypatch.setattr(db.session, "commit", gercek)
    db.session.expire_all()
    assert db.session.get(Kullanici, uid) is not None
    assert db.session.get(AcilCagri, cid).iletisim == "0555 222 33 44"   # yarım kalan değişiklik geri alındı
