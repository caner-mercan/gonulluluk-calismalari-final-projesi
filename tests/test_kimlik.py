"""Faz 2: kayıt, giriş, roller, profil, arayüz iskeleti."""
from sqlalchemy import select

from app.extensions import db
from app.models import Kullanici
from conftest import PAROLA, csrf_al, form_gonder, giris_yap

GECERLI = dict(
    ad_soyad="Ahmet Yılmaz", eposta="ahmet@ornek.test", sifre="Parola12345", sifre_tekrar="Parola12345",
    telefon="0555 000 00 00", sehir="Bartın", kan_grubu="A+", rol="gonullu",
    bildirim_izni="y", kvkk_onay="y",
)


def kayit(client, **degisiklik):
    veri = {**GECERLI, **degisiklik}
    veri = {k: v for k, v in veri.items() if v is not None}
    return form_gonder(client, "/kayit", veri)


def kullanici(eposta):
    db.session.expire_all()
    return db.session.scalar(select(Kullanici).where(Kullanici.eposta == eposta))


# ---------- kayıt (UC-01) ----------
def test_kayit_basarili_ve_parola_hashli(client):
    r = kayit(client)
    assert r.status_code == 302 and r.headers["Location"].endswith("/giris")
    k = kullanici("ahmet@ornek.test")
    assert k.rol == "gonullu" and k.bildirim_izni is True and k.kan_grubu == "A+"
    assert k.sifre_hash != "Parola12345" and k.sifre_hash.startswith("pbkdf2:sha256:")
    assert "Parola12345" not in k.sifre_hash and k.check_password("Parola12345")


def test_kvkk_onayi_olmadan_kayit_olmaz(client):
    r = kayit(client, kvkk_onay=None)
    assert r.status_code == 400 and "KVKK onayı zorunludur" in r.get_data(as_text=True)
    assert kullanici("ahmet@ornek.test") is None


def test_kvkk_onay_tarihi_kaydedilir(client):
    kayit(client)
    assert kullanici("ahmet@ornek.test").kvkk_onay_tarihi is not None


def test_ayni_eposta_ikinci_kez_kaydedilmez_buyuk_kucuk_harf_duyarsiz(client):
    kayit(client)
    r = kayit(client, eposta="  AHMET@Ornek.test ")
    assert r.status_code == 400 and "zaten bir hesap var" in r.get_data(as_text=True)
    assert db.session.query(Kullanici).count() == 1


def test_eposta_kucuk_harfe_cevrilir(client):
    kayit(client, eposta="Ahmet.Y@Ornek.TEST")
    assert kullanici("ahmet.y@ornek.test") is not None


def test_zayif_parola_ve_uyusmayan_tekrar_reddedilir(client):
    assert kayit(client, sifre="kisa1", sifre_tekrar="kisa1").status_code == 400
    assert kayit(client, sifre="sadeceharfler", sifre_tekrar="sadeceharfler").status_code == 400
    assert kayit(client, sifre_tekrar="Baska12345").status_code == 400
    assert db.session.query(Kullanici).count() == 0


def test_gecersiz_kan_grubu_sehir_ve_eposta_reddedilir(client):
    assert kayit(client, kan_grubu="Z+").status_code == 400
    assert kayit(client, sehir="Atlantis").status_code == 400
    assert kayit(client, eposta="eposta-degil").status_code == 400
    assert db.session.query(Kullanici).count() == 0


def test_kayitla_yonetici_olunamaz(client):
    assert kayit(client, rol="yonetici").status_code == 400
    assert db.session.query(Kullanici).count() == 0


def test_bildirim_izni_isaretlenmezse_kapali_kalir(client):
    kayit(client, bildirim_izni=None)
    assert kullanici("ahmet@ornek.test").bildirim_izni is False


# ---------- giriş / çıkış (UC-02) ----------
def test_dogru_giris_panele_gider(client, kullanici_olustur):
    k = kullanici_olustur()
    r = giris_yap(client, k.eposta)
    assert r.status_code == 302 and r.headers["Location"].endswith("/panel")
    assert client.get("/panel").status_code == 200


def test_hatali_giriste_ayni_genel_mesaj(client, kullanici_olustur):
    k = kullanici_olustur()
    yanlis_parola = giris_yap(client, k.eposta, "YanlisParola1")
    olmayan = giris_yap(client, "yok@ornek.test")
    for r in (yanlis_parola, olmayan):
        assert r.status_code == 401
        assert "E-posta veya parola hatalı." in r.get_data(as_text=True)
    assert client.get("/panel").status_code == 302


def test_pasif_hesap_giris_yapamaz(client, kullanici_olustur):
    k = kullanici_olustur(aktif_mi=False)
    assert giris_yap(client, k.eposta).status_code == 401


def test_cikis_oturumu_kapatir(client, kullanici_olustur):
    k = kullanici_olustur()
    giris_yap(client, k.eposta)
    r = form_gonder(client, "/cikis", {}, form_sayfasi="/panel")
    assert r.status_code == 302
    assert client.get("/panel").status_code == 302


def test_cikis_get_ile_yapilamaz(client, kullanici_olustur):
    giris_yap(client, kullanici_olustur().eposta)
    assert client.get("/cikis").status_code == 405


def test_pasife_alinan_kullanicinin_acik_oturumu_biter(client, kullanici_olustur):
    k = kullanici_olustur()
    giris_yap(client, k.eposta)
    k.aktif_mi = False
    db.session.commit()
    assert client.get("/panel").status_code == 302


def test_giris_sonrasi_next_yalniz_site_ici(client, kullanici_olustur):
    k = kullanici_olustur()
    r = form_gonder(client, "/giris?next=https://kotu.example/", {"eposta": k.eposta, "sifre": PAROLA},
                    form_sayfasi="/giris")
    assert r.headers["Location"].endswith("/panel")
    client.post("/cikis", data={"csrf_token": csrf_al(client, "/panel")})
    r = form_gonder(client, "/giris?next=//kotu.example", {"eposta": k.eposta, "sifre": PAROLA}, form_sayfasi="/giris")
    assert r.headers["Location"].endswith("/panel")
    client.post("/cikis", data={"csrf_token": csrf_al(client, "/panel")})
    r = form_gonder(client, "/giris?next=/profil", {"eposta": k.eposta, "sifre": PAROLA}, form_sayfasi="/giris")
    assert r.headers["Location"].endswith("/profil")


def test_oturum_kalici_ve_cerez_bayraklari(app, client, kullanici_olustur):
    r = giris_yap(client, kullanici_olustur().eposta)
    cerez = [c for c in r.headers.getlist("Set-Cookie") if c.startswith("session=")][0]
    assert "HttpOnly" in cerez and "SameSite=Lax" in cerez
    assert app.config["PERMANENT_SESSION_LIFETIME"].total_seconds() == 30 * 60
    assert "Expires=" in cerez  # kalıcı oturum: zaman aşımı tarayıcıya bildirilir


# ---------- CSRF ----------
def test_csrf_belirteci_olmadan_post_reddedilir(client, kullanici_olustur):
    k = kullanici_olustur()
    assert client.post("/giris", data={"eposta": k.eposta, "sifre": PAROLA}).status_code == 400
    assert client.post("/kayit", data=GECERLI).status_code == 400
    assert db.session.query(Kullanici).count() == 1


def test_csrf_olmadan_profil_ve_cikis_degismez(client, kullanici_olustur):
    k = kullanici_olustur(ad_soyad="Eski Ad")
    giris_yap(client, k.eposta)
    assert client.post("/profil", data={"ad_soyad": "Yeni", "sehir": "Bartın", "kan_grubu": "A+"}).status_code == 400
    assert client.post("/cikis").status_code == 400
    assert kullanici(k.eposta).ad_soyad == "Eski Ad"
    assert client.get("/panel").status_code == 200


def test_tum_post_formlari_csrf_alani_tasiyor(client, kullanici_olustur):
    for url in ("/giris", "/kayit"):
        assert 'name="csrf_token"' in client.get(url).get_data(as_text=True)
    giris_yap(client, kullanici_olustur().eposta)
    for url in ("/profil", "/panel"):  # panelde çıkış formu
        assert 'name="csrf_token"' in client.get(url).get_data(as_text=True)


# ---------- roller ----------
def test_girissiz_korumali_sayfalar_girise_yonlendirir(client):
    for url in ("/profil", "/panel", "/yonetici"):
        r = client.get(url)
        assert r.status_code == 302 and "/giris" in r.headers["Location"], url


def test_giristen_sonra_asil_sayfaya_donulur(client, kullanici_olustur):
    k = kullanici_olustur()
    assert "next=" in client.get("/profil").headers["Location"] and "/profil" in client.get("/profil").headers["Location"]
    r = form_gonder(client, "/giris?next=/profil", {"eposta": k.eposta, "sifre": PAROLA}, form_sayfasi="/giris")
    assert r.headers["Location"].endswith("/profil")


def test_parola_kutularinda_goster_dugmesi_var(client):
    assert client.get("/giris").get_data(as_text=True).count('class="kd-goz"') == 1
    assert client.get("/kayit").get_data(as_text=True).count('class="kd-goz"') == 2
    assert client.get("/static/js/parola-goster.js").status_code == 200


def test_gonullu_ve_talep_sahibi_yonetici_sayfasina_giremez(client, kullanici_olustur):
    for rol in ("gonullu", "talep_sahibi"):
        k = kullanici_olustur(rol=rol)
        giris_yap(client, k.eposta)
        r = client.get("/yonetici")
        assert r.status_code == 403 and "erişim yetkin yok" in r.get_data(as_text=True)
        form_gonder(client, "/cikis", {}, form_sayfasi="/panel")


def test_yonetici_yonetici_sayfasini_gorur(client, kullanici_olustur):
    giris_yap(client, kullanici_olustur(rol="yonetici").eposta)
    r = client.get("/yonetici")
    assert r.status_code == 200 and "Yönetici paneli" in r.get_data(as_text=True)


# ---------- profil (UC-03) ----------
def test_profil_guncellemesi_veritabanina_yazilir(client, kullanici_olustur):
    k = kullanici_olustur(bildirim_izni=True)
    giris_yap(client, k.eposta)
    r = form_gonder(client, "/profil", {
        "ad_soyad": "Yeni Ad", "telefon": "", "sehir": "Zonguldak", "kan_grubu": "0-",
    })
    assert r.status_code == 302
    g = kullanici(k.eposta)
    assert (g.ad_soyad, g.sehir, g.kan_grubu, g.telefon, g.bildirim_izni) == ("Yeni Ad", "Zonguldak", "0-", None, False)


def test_profilde_gecersiz_kan_grubu_reddedilir(client, kullanici_olustur):
    k = kullanici_olustur()
    giris_yap(client, k.eposta)
    r = form_gonder(client, "/profil", {"ad_soyad": "X Y", "sehir": "Bartın", "kan_grubu": "Q+"})
    assert r.status_code == 400
    assert kullanici(k.eposta).kan_grubu == "A+"


def test_profilde_rol_ve_eposta_degistirilemez(client, kullanici_olustur):
    k = kullanici_olustur()
    giris_yap(client, k.eposta)
    form_gonder(client, "/profil", {
        "ad_soyad": "X Y", "sehir": "Bartın", "kan_grubu": "A+", "rol": "yonetici", "eposta": "baska@ornek.test",
    })
    g = kullanici(k.eposta)
    assert g is not None and g.rol == "gonullu"


# ---------- arayüz iskeleti ----------
def test_ana_sayfa_dinamik_sayilar_ve_bos_durum(client, kullanici_olustur, cagri_olustur):
    html = client.get("/").get_data(as_text=True)
    assert "Şu an aktif ilan yok" in html and "İlk kayıtlar bekleniyor" in html
    kullanici_olustur(bildirim_izni=True)
    kullanici_olustur(bildirim_izni=False)
    kullanici_olustur(rol="yonetici")  # üye sayısına girmez
    cagri_olustur()
    html = client.get("/").get_data(as_text=True)
    assert "Bildirim izni açık: %50" in html
    assert ">1 <span" in html  # aktif ilan sayısı


def test_panel_bos_durum_ve_bildirim_kapali_mesaji(client, kullanici_olustur):
    k = kullanici_olustur(bildirim_izni=False)
    giris_yap(client, k.eposta)
    html = client.get("/panel").get_data(as_text=True)
    assert "Bildirimler kapalı" in html and "Henüz bağış kaydın yok" in html
    assert "bağışa uygunluğu kan merkezi belirler" in html


def test_panel_eslesen_cagriyi_ve_gecen_gunu_gosterir(client, kullanici_olustur, cagri_olustur):
    from datetime import date, timedelta

    from app.models import BagisKaydi
    from app.services import eslesen_gonullulere_bildir

    k = kullanici_olustur()
    c = cagri_olustur(kurum_adi="Test Hastanesi")
    db.session.add(BagisKaydi(kullanici_id=k.kullanici_id, bagis_tarihi=date.today() - timedelta(days=105)))
    eslesen_gonullulere_bildir(c.cagri_id)
    db.session.commit()
    giris_yap(client, k.eposta)
    html = client.get("/panel").get_data(as_text=True)
    assert "Test Hastanesi" in html and "105 Gün" in html


def test_hata_sayfalari_ozel_sablonla(client):
    r = client.get("/yok-boyle-bir-sayfa")
    assert r.status_code == 404 and "Sayfa bulunamadı" in r.get_data(as_text=True)


def test_guvenlik_basliklari_ve_saglik_ucu(client):
    r = client.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert client.get("/saglik").get_json() == {"durum": "ok"}


def test_sayfalar_tek_sablonu_ve_yerel_bootstrapi_kullanir(client):
    for url in ("/", "/giris", "/kayit"):
        html = client.get(url).get_data(as_text=True)
        assert "vendor/bootstrap/bootstrap.min.css" in html and 'lang="tr"' in html
        assert "cdn." not in html  # dış kaynağa bağımlılık yok: her ortamda çalışır


def test_kvkk_aydinlatma_metni_herkese_acik_ve_kayit_formundan_baglantili(client):
    r = client.get("/kvkk")
    assert r.status_code == 200 and "KVKK Aydınlatma Metni" in r.get_data(as_text=True)
    assert 'href="/kvkk"' in client.get("/kayit").get_data(as_text=True)
