"""E-posta ile parola yenileme: bağlantı, tek kullanım, süre, gizlilik ve sınır."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.auth import sifirlama
from app.extensions import db
from conftest import PAROLA, form_gonder, giris_yap, oturum

YENI = "YeniParola9"


@pytest.fixture
def brevo(app):
    """Sahte Brevo sunucusu: gelen istekleri kaydeder."""
    gelen = []

    class Isleyici(BaseHTTPRequestHandler):
        def do_POST(self):
            gelen.append((self.headers["api-key"], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            self.send_response(201)
            self.end_headers()

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), Isleyici)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    app.config.update(BREVO_API_KEY="test-anahtar", BREVO_URL=f"http://127.0.0.1:{s.server_port}/",
                      EPOSTA_GONDEREN="proje@ornek.test", UYGULAMA_URL="https://kandostum.example")
    yield gelen
    s.shutdown()
    s.server_close()


def iste(app, eposta, **kw):
    return form_gonder(app.test_client(), "/parolami-unuttum", {"eposta": eposta}, **kw)


def yol(gelen):
    return re.search(r"https://kandostum\.example(/parola-sifirla/\S+)", gelen[-1][1]["textContent"]).group(1)


def yenile(app, url, parola=YENI, tekrar=None):
    return form_gonder(app.test_client(), url, {"sifre": parola, "sifre_tekrar": tekrar or parola})


def test_uctan_uca_yenileme_tek_kullanimlik(app, brevo, kullanici_olustur):
    k = kullanici_olustur()
    acik_oturum = oturum(app, k)
    app.config["WTF_CSRF_ENABLED"] = False  # sahte Host ile çerez taşınmaz; burada yalnızca bağlantı adresi sınanır
    r = app.test_client().post("/parolami-unuttum", data={"eposta": k.eposta.upper()}, headers={"Host": "kotu.example"})
    app.config["WTF_CSRF_ENABLED"] = True
    assert r.status_code == 302
    anahtar, ileti = brevo[0]
    assert anahtar == "test-anahtar" and ileti["to"] == [{"email": k.eposta}]
    assert "kotu.example" not in ileti["textContent"]
    url = yol(brevo)
    assert yenile(app, url, "kisa1").status_code == 400
    assert yenile(app, url, tekrar="Farkli1234").status_code == 400
    assert yenile(app, url).status_code == 302
    assert giris_yap(app.test_client(), k.eposta, PAROLA).status_code == 401
    assert giris_yap(app.test_client(), k.eposta, YENI).status_code == 302
    assert acik_oturum.get("/panel").status_code == 302  # eski oturumlar kapanır
    r = app.test_client().get(url)
    assert r.status_code == 302 and r.headers["Location"].endswith("/parolami-unuttum")


def test_kayitsiz_eposta_ayni_yaniti_alir(app, brevo, kullanici_olustur):
    k = kullanici_olustur()
    var, yok = iste(app, k.eposta, follow_redirects=True), iste(app, "yok@ornek.test", follow_redirects=True)
    temizle = lambda r: re.sub(r'value="[^"]+"', "", r.get_data(as_text=True))
    assert var.status_code == yok.status_code == 200 and temizle(var) == temizle(yok)
    assert len(brevo) == 1


def test_pasif_hesaba_gonderilmez(app, brevo, kullanici_olustur):
    iste(app, kullanici_olustur(aktif_mi=False).eposta)
    assert brevo == []


def test_suresi_dolan_ve_bozuk_baglanti_gecersiz(app, kullanici_olustur):
    k = kullanici_olustur()
    b = sifirlama.belirtec_uret(k)
    assert sifirlama.belirtec_coz(b).kullanici_id == k.kullanici_id
    assert sifirlama.belirtec_coz(b[:-2] + "xx") is None
    app.config["SIFIRLAMA_DAKIKA"] = -1
    assert sifirlama.belirtec_coz(b) is None


def test_istek_siniri(app, brevo, kullanici_olustur):
    k = kullanici_olustur()
    for _ in range(5):
        assert iste(app, k.eposta).status_code == 302
    assert len(brevo) == 3
    assert giris_yap(app.test_client(), k.eposta).status_code == 302  # yenileme istekleri girişi kilitlemez


def test_ayar_yoksa_kapali(app, kullanici_olustur):
    r = app.test_client().get("/parolami-unuttum")
    assert r.status_code == 200 and "şu an kullanılamıyor" in r.get_data(as_text=True)


def test_servis_hatasi_siteyi_bozmaz(app, brevo, kullanici_olustur):
    app.config["BREVO_URL"] = "http://127.0.0.1:1/"
    assert iste(app, kullanici_olustur().eposta).status_code == 302


def test_parola_degistirince_diger_oturum_kapanir(app, kullanici_olustur):
    k = kullanici_olustur()
    bu, diger = oturum(app, k), oturum(app, k)
    form_gonder(bu, "/hesap/parola", {"sifre": PAROLA, "yeni_sifre": YENI, "yeni_tekrar": YENI})
    assert bu.get("/panel").status_code == 200 and diger.get("/panel").status_code == 302
