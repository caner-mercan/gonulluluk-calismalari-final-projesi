"""Faz 4: eşleştirme, aktif çağrılar, bildirimler, iletişim gizliliği, e-posta, uçtan uca akış."""
import socketserver
import threading
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.extensions import db
from app.models import AcilCagri, Bildirim, utcnow
from conftest import PAROLA, csrf_al, form_gonder, giris_yap, ilan_gonder, oturum

TELEFON = "0555 123 45 67"


def onayla(app, cagri, yonetici):
    y = oturum(app, yonetici)
    return form_gonder(y, f"/yonetici/ilan/{cagri.cagri_id}/onayla", {}, form_sayfasi="/yonetici")


def bildirim_alicilari(cagri_id):
    db.session.expire_all()
    return set(db.session.scalars(select(Bildirim.kullanici_id).where(Bildirim.cagri_id == cagri_id)))


# ---------- eşleştirme UC-08'e bağlı (B4-01) ----------
def test_onay_yalniz_eslesenlere_tam_bir_bildirim_uretir(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi", kan_grubu="B+")
    yon = kullanici_olustur(rol="yonetici")
    esleser = kullanici_olustur(sehir="Bartın", kan_grubu="A+")
    kullanici_olustur(sehir="Bartın", kan_grubu="B+")        # kan grubu farklı
    kullanici_olustur(sehir="Zonguldak", kan_grubu="A+")     # şehir farklı
    kullanici_olustur(sehir="Bartın", kan_grubu="A+", bildirim_izni=False)
    c = cagri_olustur(durum="incelemede", olusturan_id=sahip.kullanici_id)
    assert bildirim_alicilari(c.cagri_id) == set()           # onaylanmadan bildirim yok
    onayla(app, c, yon)
    assert bildirim_alicilari(c.cagri_id) == {esleser.kullanici_id}


def test_ilan_sahibine_bildirim_gitmez(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi", sehir="Bartın", kan_grubu="A+", bildirim_izni=True)
    c = cagri_olustur(durum="incelemede", olusturan_id=sahip.kullanici_id)
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    assert bildirim_alicilari(c.cagri_id) == set()


def test_ayni_ilan_iki_kez_onaylansa_cift_bildirim_olmaz(app, kullanici_olustur, cagri_olustur):
    kullanici_olustur()
    c = cagri_olustur(durum="incelemede")
    yon = kullanici_olustur(rol="yonetici")
    onayla(app, c, yon)
    onayla(app, c, yon)
    assert db.session.scalar(select(func.count()).select_from(Bildirim)) == 1


def test_reddedilen_ilan_bildirim_uretmez(app, kullanici_olustur, cagri_olustur):
    kullanici_olustur()
    c = cagri_olustur(durum="incelemede")
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    form_gonder(y, f"/yonetici/ilan/{c.cagri_id}/reddet", {"gerekce": "Mükerrer ilan"}, form_sayfasi="/yonetici/ilanlar")
    assert db.session.scalar(select(func.count()).select_from(Bildirim)) == 0


def test_onay_sonrasi_kayit_olan_gonullu_gecmis_ilandan_bildirim_almaz(app, kullanici_olustur, cagri_olustur):
    c = cagri_olustur(durum="incelemede")
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    gec_gelen = kullanici_olustur()
    assert bildirim_alicilari(c.cagri_id) == set()
    # ama aktif çağrılar sayfasında yine de görebilir
    assert "Bartın Devlet Hastanesi" in oturum(app, gec_gelen).get("/ilanlar").get_data(as_text=True)


# ---------- aktif çağrılar (B4-02) ----------
def test_aktif_cagrilar_girise_bagli(app):
    r = app.test_client().get("/ilanlar")
    assert r.status_code == 302 and "/giris" in r.headers["Location"]


def test_liste_yalniz_aktif_ve_suresi_dolmamis(app, kullanici_olustur, cagri_olustur):
    simdi = utcnow()
    cagri_olustur(kurum_adi="AKTIF-IYI")
    for durum in ("incelemede", "reddedildi", "karsilandi", "iptal", "suresi_doldu"):
        cagri_olustur(kurum_adi=f"GIZLI-{durum}", durum=durum)
    cagri_olustur(kurum_adi="GIZLI-gecmis", olusturma_tarihi=simdi - timedelta(hours=30), son_gecerlilik=simdi - timedelta(seconds=5))
    html = oturum(app, kullanici_olustur()).get("/ilanlar").get_data(as_text=True)
    assert "AKTIF-IYI" in html and "GIZLI-" not in html


def test_liste_sehir_ve_kan_grubu_filtresi(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(kurum_adi="Bartın-A+", sehir="Bartın", kan_grubu="A+")
    cagri_olustur(kurum_adi="Bartın-0-", sehir="Bartın", kan_grubu="0-")
    cagri_olustur(kurum_adi="Zonguldak-A+", sehir="Zonguldak", kan_grubu="A+")
    g = oturum(app, kullanici_olustur())
    html = g.get("/ilanlar?sehir=Bartın&kan_grubu=A%2B").get_data(as_text=True)
    assert "Bartın-A+" in html and "Bartın-0-" not in html and "Zonguldak-A+" not in html
    html = g.get("/ilanlar?kan_grubu=A%2B").get_data(as_text=True)
    assert "Bartın-A+" in html and "Zonguldak-A+" in html and "Bartın-0-" not in html


def test_liste_bozuk_filtre_degerleri_yok_sayilir(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(kurum_adi="Her-Zaman-Gorunur")
    g = oturum(app, kullanici_olustur())
    for sorgu in ("sehir=' OR '1'='1", "kan_grubu=<script>", "sayfa=abc", "sayfa=-5", "sayfa=999999", "sehir[]=x"):
        r = g.get("/ilanlar?" + sorgu)
        assert r.status_code == 200, sorgu
    assert "Her-Zaman-Gorunur" in g.get("/ilanlar?sehir=' OR '1'='1").get_data(as_text=True)


def test_liste_sayfalama(app, kullanici_olustur, cagri_olustur):
    for i in range(23):
        cagri_olustur(kurum_adi=f"Hastane-{i:02d}")
    g = oturum(app, kullanici_olustur())
    s1 = g.get("/ilanlar").get_data(as_text=True)
    s2 = g.get("/ilanlar?sayfa=2").get_data(as_text=True)
    import re

    kart = lambda html: len(re.findall(r'href="/ilan/\d+"', html))  # noqa: E731
    assert kart(s1) == 20 and kart(s2) == 3 and "23 aktif çağrı" in s1


def test_kalan_sure_rozeti(app, kullanici_olustur, cagri_olustur):
    simdi = utcnow()
    cagri_olustur(olusturma_tarihi=simdi, son_gecerlilik=simdi + timedelta(hours=2, minutes=30, seconds=30))
    html = oturum(app, kullanici_olustur()).get("/ilanlar").get_data(as_text=True)
    assert "2 sa 30 dk kaldı" in html


def test_eslesen_ilan_rozetle_isaretlenir(app, kullanici_olustur, cagri_olustur):
    g = kullanici_olustur()
    c = cagri_olustur(durum="incelemede")
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    assert "Sana eşleşti" in oturum(app, g).get("/ilanlar").get_data(as_text=True)


# ---------- bildirim listesi, okundu, rozet (B4-03) ----------
def test_bildirim_listesi_rozet_ve_okundu(app, kullanici_olustur, cagri_olustur):
    g = kullanici_olustur()
    c = cagri_olustur(durum="incelemede", kurum_adi="Rozetli Hastane")
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    s = oturum(app, g)
    html = s.get("/bildirimler").get_data(as_text=True)
    assert "Rozetli Hastane" in html and ">Yeni<" in html and 'aria-label="1 okunmamış"' in html
    s.get(f"/ilan/{c.cagri_id}")  # detayı açmak okundu yapar
    html = s.get("/bildirimler").get_data(as_text=True)
    assert ">Yeni<" not in html and "okunmamış" not in html


def test_tumunu_okundu_yap(app, kullanici_olustur, cagri_olustur):
    g = kullanici_olustur()
    yon = kullanici_olustur(rol="yonetici")
    for i in range(3):
        onayla(app, cagri_olustur(durum="incelemede", kurum_adi=f"H{i}"), yon)
    s = oturum(app, g)
    assert 'aria-label="3 okunmamış"' in s.get("/bildirimler").get_data(as_text=True)
    form_gonder(s, "/bildirimler/tumunu-oku", {}, form_sayfasi="/bildirimler")
    assert "okunmamış" not in s.get("/bildirimler").get_data(as_text=True)


def test_bildirimler_kisiye_ozel(app, kullanici_olustur, cagri_olustur):
    a, b = kullanici_olustur(), kullanici_olustur(kan_grubu="0-")
    c = cagri_olustur(durum="incelemede", kurum_adi="Sadece-A-ya")
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    assert "Sadece-A-ya" in oturum(app, a).get("/bildirimler").get_data(as_text=True)
    assert "Sadece-A-ya" not in oturum(app, b).get("/bildirimler").get_data(as_text=True)
    assert app.test_client().get("/bildirimler").status_code == 302


def test_rozet_suresi_dolan_ilani_saymaz(app, kullanici_olustur, cagri_olustur):
    g = kullanici_olustur()
    c = cagri_olustur(durum="incelemede")
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    AcilCagri.query.filter_by(cagri_id=c.cagri_id).update(
        {"olusturma_tarihi": utcnow() - timedelta(hours=30), "son_gecerlilik": utcnow() - timedelta(minutes=1)})
    db.session.commit()
    assert "okunmamış" not in oturum(app, g).get("/bildirimler").get_data(as_text=True)


# ---------- iletişim bilgisi sızıntısı (R-02) ----------
def test_iletisim_listede_ve_bildirimlerde_hic_gorunmez(app, kullanici_olustur, cagri_olustur):
    g = kullanici_olustur()
    c = cagri_olustur(durum="incelemede", iletisim=TELEFON)
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    s = oturum(app, g)
    for url in ("/ilanlar", "/bildirimler", "/panel", "/"):
        assert TELEFON not in s.get(url).get_data(as_text=True), url
    assert TELEFON not in app.test_client().get("/").get_data(as_text=True)


def test_iletisim_yalniz_eslesen_kullaniciya_ve_yayindayken(app, kullanici_olustur, cagri_olustur):
    eslesen = kullanici_olustur()
    eslesmeyen = kullanici_olustur(kan_grubu="0-")
    baska_sehir = kullanici_olustur(sehir="Zonguldak")
    c = cagri_olustur(durum="incelemede", iletisim=TELEFON)
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    assert TELEFON in oturum(app, eslesen).get(f"/ilan/{c.cagri_id}").get_data(as_text=True)
    for k in (eslesmeyen, baska_sehir):  # ilanı görebilirler (aktif) ama iletişimi göremezler
        r = oturum(app, k).get(f"/ilan/{c.cagri_id}")
        assert r.status_code == 200 and TELEFON not in r.get_data(as_text=True)
    assert TELEFON not in app.test_client().get(f"/ilan/{c.cagri_id}").get_data(as_text=True)


def test_suresi_dolmus_ilanda_eslesene_iletisim_gosterilmez(app, kullanici_olustur, cagri_olustur):
    g = kullanici_olustur()
    c = cagri_olustur(durum="incelemede", iletisim=TELEFON)
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    s = oturum(app, g)
    assert TELEFON in s.get(f"/ilan/{c.cagri_id}").get_data(as_text=True)
    AcilCagri.query.filter_by(cagri_id=c.cagri_id).update(
        {"olusturma_tarihi": utcnow() - timedelta(hours=30), "son_gecerlilik": utcnow() - timedelta(minutes=1)})
    db.session.commit()
    r = s.get(f"/ilan/{c.cagri_id}")
    assert r.status_code == 200 and TELEFON not in r.get_data(as_text=True)


def test_kapatilan_ilanda_eslesene_iletisim_gosterilmez(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi", kan_grubu="B-")
    g = kullanici_olustur()
    c = cagri_olustur(durum="incelemede", iletisim=TELEFON, olusturan_id=sahip.kullanici_id)
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    form_gonder(oturum(app, sahip), f"/ilan/{c.cagri_id}/kapat", {"islem": "karsilandi"}, form_sayfasi="/ilanlarim")
    r = oturum(app, g).get(f"/ilan/{c.cagri_id}")
    assert r.status_code == 200 and TELEFON not in r.get_data(as_text=True) and "Karşılandı" in r.get_data(as_text=True)


def test_sahip_ve_yonetici_iletisimi_gorur(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi", kan_grubu="B-")
    c = cagri_olustur(iletisim=TELEFON, olusturan_id=sahip.kullanici_id)
    assert TELEFON in oturum(app, sahip).get(f"/ilan/{c.cagri_id}").get_data(as_text=True)
    assert TELEFON in oturum(app, kullanici_olustur(rol="yonetici")).get(f"/ilan/{c.cagri_id}").get_data(as_text=True)


# ---------- e-posta bildirimi (B4-04, isteğe bağlı) ----------
class _SMTPSunucu(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self):
        self.iletiler = []
        super().__init__(("127.0.0.1", 0), _SMTPIsleyici)


class _SMTPIsleyici(socketserver.StreamRequestHandler):
    def handle(self):
        yaz = lambda s: self.wfile.write(s.encode() + b"\r\n")  # noqa: E731
        yaz("220 test")
        veri, govde, kimden, kime = False, [], "", []
        for ham in self.rfile:
            satir = ham.decode(errors="replace")
            if veri:
                if satir == ".\r\n":
                    veri = False
                    self.server.iletiler.append({"kime": kime, "govde": "".join(govde)})
                    govde, kime = [], []
                    yaz("250 ok")
                else:
                    govde.append(satir)
                continue
            komut = satir[:4].upper()
            if komut in ("EHLO", "HELO"):
                yaz("250 test")
            elif komut == "MAIL":
                yaz("250 ok")
            elif komut == "RCPT":
                kime.append(satir.split(":", 1)[1].strip().strip("<>"))
                yaz("250 ok")
            elif komut == "DATA":
                yaz("354 devam")
                veri = True
            elif komut == "QUIT":
                yaz("221 bye")
                break
            else:
                yaz("250 ok")


@pytest.fixture
def smtp_sunucu():
    sunucu = _SMTPSunucu()
    iplik = threading.Thread(target=sunucu.serve_forever, daemon=True)
    iplik.start()
    yield sunucu
    sunucu.shutdown()
    sunucu.server_close()


def test_eposta_varsayilan_kapali_hicbir_sey_gonderilmez(app, smtp_sunucu, kullanici_olustur, cagri_olustur):
    assert app.config["EPOSTA_BILDIRIM"] is False
    app.config.update(SMTP_HOST="127.0.0.1", SMTP_PORT=smtp_sunucu.server_address[1], SMTP_TLS=False)
    kullanici_olustur()
    onayla(app, cagri_olustur(durum="incelemede"), kullanici_olustur(rol="yonetici"))
    assert smtp_sunucu.iletiler == []


def test_eposta_acikken_gonderilir_ve_telefon_icermez(app, smtp_sunucu, kullanici_olustur, cagri_olustur):
    app.config.update(EPOSTA_BILDIRIM=True, SMTP_HOST="127.0.0.1", SMTP_PORT=smtp_sunucu.server_address[1],
                      SMTP_TLS=False, UYGULAMA_URL="https://kandostum.example")
    g = kullanici_olustur(eposta="gonullu@ornek.test", eposta_izni=True)
    kullanici_olustur()  # eşleşir ama e-posta izni yok
    kullanici_olustur(kan_grubu="0-", eposta_izni=True)  # eşleşmeyen: e-posta almaz
    c = cagri_olustur(durum="incelemede", iletisim=TELEFON)
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    assert len(smtp_sunucu.iletiler) == 1
    from email import message_from_string, policy

    ham = smtp_sunucu.iletiler[0]
    assert ham["kime"] == [g.eposta]
    metin = message_from_string(ham["govde"], policy=policy.default).get_content()  # QP kodunu çöz
    assert TELEFON not in ham["govde"] and TELEFON not in metin
    assert "A+" not in metin
    assert f"https://kandostum.example/ilan/{c.cagri_id}" in metin and "sağlık kuruluşu belirler" in metin


def test_eposta_hatasi_onayi_bozmaz(app, kullanici_olustur, cagri_olustur):
    app.config.update(EPOSTA_BILDIRIM=True, SMTP_HOST="127.0.0.1", SMTP_PORT=1, SMTP_TLS=False)  # kapalı port
    kullanici_olustur(eposta_izni=True)
    c = cagri_olustur(durum="incelemede")
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    db.session.expire_all()
    assert db.session.get(AcilCagri, c.cagri_id).durum == "aktif"
    assert db.session.scalar(select(func.count()).select_from(Bildirim)) == 1


def test_yonetici_de_eslesirse_bildirim_alir(app, kullanici_olustur, cagri_olustur):
    diger = kullanici_olustur(rol="yonetici", bildirim_izni=True)
    c = cagri_olustur(durum="incelemede")
    onayla(app, c, kullanici_olustur(rol="yonetici"))
    assert bildirim_alicilari(c.cagri_id) == {diger.kullanici_id}


def test_eposta_izni_profilden_acilip_kapanir(app, kullanici_olustur):
    k = kullanici_olustur()
    s = oturum(app, k)
    veri = dict(ad_soyad="Test Kişi", sehir="Bartın", kan_grubu="A+", bildirim_izni="y")
    for ek, beklenen in (({"eposta_izni": "y"}, True), ({}, False)):
        form_gonder(s, "/profil", {**veri, **ek})
        db.session.expire_all()
        assert k.eposta_izni is beklenen


def test_bekleyen_ilan_uyarisi_yalniz_yoneticide(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(durum="incelemede")
    y, g = oturum(app, kullanici_olustur(rol="yonetici")), oturum(app, kullanici_olustur())
    assert "Onay bekleyen 1 ilan var" in y.get("/ilanlar").get_data(as_text=True)
    assert "Onay bekleyen" not in g.get("/ilanlar").get_data(as_text=True)


# ---------- uçtan uca (B4-05) ----------
def test_uctan_uca_ilan_onay_eslesme_bildirim(app, client, kullanici_olustur):
    """Gerçek kullanıcı akışı: kayıt formu → ilan → yönetici onayı → gönüllü bildirimi → kapatma."""
    def kayit(c, eposta, rol, kan):
        r = form_gonder(c, "/kayit", dict(
            ad_soyad="Test Kişi", eposta=eposta, sifre=PAROLA, sifre_tekrar=PAROLA, sehir="Bartın",
            kan_grubu=kan, rol=rol, bildirim_izni="y", kvkk_onay="y"))
        assert r.status_code == 302

    sahip_c, esl_c, eslesmeyen_c = app.test_client(), app.test_client(), app.test_client()
    kayit(sahip_c, "sahip@ornek.test", "talep_sahibi", "0-")
    kayit(esl_c, "esleyen@ornek.test", "gonullu", "A+")
    kayit(eslesmeyen_c, "disarida@ornek.test", "gonullu", "B+")
    yonetici = kullanici_olustur(rol="yonetici", eposta="yon@ornek.test")
    for c, e in ((sahip_c, "sahip@ornek.test"), (esl_c, "esleyen@ornek.test"), (eslesmeyen_c, "disarida@ornek.test")):
        giris_yap(c, e)

    assert ilan_gonder(sahip_c, kurum_adi="Uçtan Uca Hastanesi", iletisim=TELEFON).status_code == 302
    cagri = db.session.scalar(select(AcilCagri))
    assert cagri.durum == "incelemede"
    assert "Uçtan Uca Hastanesi" not in esl_c.get("/ilanlar").get_data(as_text=True)

    y = oturum(app, yonetici)
    assert "Uçtan Uca Hastanesi" in y.get("/yonetici/ilanlar").get_data(as_text=True)
    form_gonder(y, f"/yonetici/ilan/{cagri.cagri_id}/onayla", {}, form_sayfasi="/yonetici/ilanlar")

    assert "Uçtan Uca Hastanesi" in esl_c.get("/bildirimler").get_data(as_text=True)
    assert "Uçtan Uca Hastanesi" not in eslesmeyen_c.get("/bildirimler").get_data(as_text=True)
    assert TELEFON in esl_c.get(f"/ilan/{cagri.cagri_id}").get_data(as_text=True)
    assert TELEFON not in eslesmeyen_c.get(f"/ilan/{cagri.cagri_id}").get_data(as_text=True)

    form_gonder(sahip_c, f"/ilan/{cagri.cagri_id}/kapat", {"islem": "karsilandi"}, form_sayfasi="/ilanlarim")
    assert "Uçtan Uca Hastanesi" not in esl_c.get("/ilanlar").get_data(as_text=True)
    assert TELEFON not in esl_c.get(f"/ilan/{cagri.cagri_id}").get_data(as_text=True)
