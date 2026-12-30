"""Parola değiştirme ekranı ve yönetici komutuyla sıfırlama."""
from app.extensions import db
from app.models import Kullanici
from conftest import PAROLA, form_gonder, giris_yap, oturum

YENI = "YeniParola9"


def _gonder(c, eski=PAROLA, yeni=YENI, tekrar=None):
    return form_gonder(c, "/hesap/parola", {"sifre": eski, "yeni_sifre": yeni, "yeni_tekrar": tekrar or yeni})


def _dogru_mu(k, parola):
    db.session.expire_all()
    return db.session.get(Kullanici, k.kullanici_id).check_password(parola)


def test_parola_degisir_eskisi_gecmez(app, kullanici_olustur):
    k = kullanici_olustur()
    assert _gonder(oturum(app, k)).status_code == 302
    assert giris_yap(app.test_client(), k.eposta, PAROLA).status_code == 401
    assert giris_yap(app.test_client(), k.eposta, YENI).status_code == 302


def test_hatali_istekler_parolayi_degistirmez(app, kullanici_olustur):
    k = kullanici_olustur()
    c = oturum(app, k)
    assert _gonder(c, eski="yanlis123").status_code == 401
    assert _gonder(c, yeni="kisa1").status_code == 400
    assert _gonder(c, yeni="yalnizharf").status_code == 400
    assert _gonder(c, tekrar="Farkli1234").status_code == 400
    assert _dogru_mu(k, PAROLA)


def test_parola_ekraninda_deneme_siniri(app, kullanici_olustur):
    k = kullanici_olustur()
    c = oturum(app, k)
    for _ in range(app.config["GIRIS_EPOSTA_SINIRI"]):
        assert _gonder(c, eski="yanlis123").status_code == 401
    r = _gonder(c)
    assert r.status_code == 429 and "Retry-After" in r.headers
    assert _dogru_mu(k, PAROLA)


def test_reset_password_komutu(app, kullanici_olustur):
    k = kullanici_olustur()
    calistir = lambda *a: app.test_cli_runner().invoke(args=["reset-password", *a])
    assert calistir("--eposta", "yok@ornek.test", "--parola", "UzunParola12").exit_code != 0
    assert calistir("--eposta", k.eposta, "--parola", "kisa1").exit_code != 0
    s = calistir("--eposta", k.eposta.upper(), "--parola", "UzunParola12")
    assert s.exit_code == 0 and "UzunParola12" not in s.output
    assert _dogru_mu(k, "UzunParola12")
