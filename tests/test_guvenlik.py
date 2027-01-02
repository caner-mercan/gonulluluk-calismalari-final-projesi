"""Faz 6: giriş deneme sınırı, yetki matrisi, güvenlik kontrolleri (XSS, SQLi, CSRF, başlıklar, çerez)."""
from datetime import timedelta

import pytest
from sqlalchemy import func, select, text

from app.extensions import db
from app.models import AcilCagri, BagisKaydi, GirisDenemesi, Kullanici, YoneticiLog, utcnow
from app.zaman import bugun
from conftest import ILAN_VERISI, PAROLA, csrf_al, form_gonder, giris_yap, ilan_gonder, oturum


def deneme_say():
    db.session.expire_all()
    return db.session.scalar(select(func.count()).select_from(GirisDenemesi))


# ---------- giriş deneme sınırı ----------
def test_bes_basarisiz_denemeden_sonra_dogru_parola_bile_reddedilir(app, kullanici_olustur):
    k = kullanici_olustur(eposta="hedef@ornek.test")
    c = app.test_client()
    for _ in range(5):
        assert giris_yap(c, "hedef@ornek.test", "YanlisParola1").status_code == 401
    r = giris_yap(c, "hedef@ornek.test", PAROLA)
    assert r.status_code == 429 and "Retry-After" in r.headers and "15 dakika" in r.get_data(as_text=True)
    assert c.get("/panel").status_code == 302          # giriş yapılamadı


def test_olmayan_hesap_da_ayni_sekilde_engellenir(app):
    c = app.test_client()
    kodlar = [giris_yap(c, "yok@ornek.test", "YanlisParola1").status_code for _ in range(7)]
    assert kodlar == [401] * 5 + [429] * 2    # hesabın var olup olmadığı davranıştan anlaşılmaz


def test_sinir_diger_e_postalari_etkilemez(app, kullanici_olustur):
    kullanici_olustur(eposta="a@ornek.test")
    b = kullanici_olustur(eposta="b@ornek.test")
    c = app.test_client()
    for _ in range(5):
        giris_yap(c, "a@ornek.test", "YanlisParola1")
    assert giris_yap(app.test_client(), "b@ornek.test").status_code == 302


def test_e_posta_buyuk_kucuk_harf_ayrimi_sinira_takilmaz(app, kullanici_olustur):
    kullanici_olustur(eposta="kucuk@ornek.test")
    c = app.test_client()
    for e in ("kucuk@ornek.test", "KUCUK@ornek.test", "Kucuk@Ornek.test", "kucuk@ornek.test", "KUCUK@ORNEK.TEST"):
        giris_yap(c, e, "YanlisParola1")
    assert giris_yap(c, "kucuk@ornek.test", PAROLA).status_code == 429


def test_basarili_giris_sayaci_sifirlar(app, kullanici_olustur):
    kullanici_olustur(eposta="sifirla@ornek.test")
    for _ in range(4):
        giris_yap(app.test_client(), "sifirla@ornek.test", "YanlisParola1")
    assert giris_yap(app.test_client(), "sifirla@ornek.test").status_code == 302
    for _ in range(4):   # sayaç sıfırlandı: yine 4 hata hakkı var
        assert giris_yap(app.test_client(), "sifirla@ornek.test", "YanlisParola1").status_code == 401
    assert giris_yap(app.test_client(), "sifirla@ornek.test").status_code == 302


def test_pencere_dolunca_kilit_acilir(app, kullanici_olustur):
    kullanici_olustur(eposta="zaman@ornek.test")
    c = app.test_client()
    for _ in range(5):
        giris_yap(c, "zaman@ornek.test", "YanlisParola1")
    assert giris_yap(c, "zaman@ornek.test").status_code == 429
    eski = utcnow() - timedelta(minutes=16)
    db.session.execute(text("UPDATE giris_denemeleri SET zaman = :z"), {"z": eski})
    db.session.commit()
    assert giris_yap(c, "zaman@ornek.test").status_code == 302


def test_ip_siniri_farkli_hesaplari_tarayan_saldirganı_durdurur(app, kullanici_olustur):
    kullanici_olustur(eposta="mağdur@ornek.test")
    app.config["GIRIS_IP_SINIRI"] = 6
    c = app.test_client()
    for i in range(6):
        assert giris_yap(c, f"tarama{i}@ornek.test", "YanlisParola1").status_code == 401
    assert giris_yap(c, "mağdur@ornek.test", PAROLA).status_code == 429


def test_deneme_tablosu_e_posta_veya_parola_saklamaz(app):
    giris_yap(app.test_client(), "gizli.kisi@ornek.test", "Cok-Gizli-Parola9")
    satirlar = db.session.execute(text("SELECT anahtar FROM giris_denemeleri")).scalars().all()
    assert len(satirlar) == 2 and any(a.startswith("ip:") for a in satirlar)
    birlesik = " ".join(satirlar)
    assert "gizli.kisi" not in birlesik and "ornek.test" not in birlesik and "Gizli-Parola" not in birlesik


def test_eski_deneme_kayitlari_temizlenir(app):
    eski = utcnow() - timedelta(hours=3)
    db.session.add_all([GirisDenemesi(anahtar="e:eski", zaman=eski) for _ in range(3)])
    db.session.commit()
    giris_yap(app.test_client(), "x@ornek.test", "YanlisParola1")
    assert db.session.scalar(select(func.count()).select_from(GirisDenemesi).where(GirisDenemesi.anahtar == "e:eski")) == 0


def test_hesap_silme_parola_denemesi_de_sinirli(app, kullanici_olustur):
    k = kullanici_olustur(eposta="silme@ornek.test")
    s = oturum(app, k)
    kodlar = [form_gonder(s, "/hesap/sil", {"sifre": "Yanlis12345"}, form_sayfasi="/hesap/sil").status_code for _ in range(6)]
    assert kodlar == [401] * 5 + [429]
    assert form_gonder(s, "/hesap/sil", {"sifre": PAROLA}, form_sayfasi="/hesap/sil").status_code == 429
    assert db.session.scalar(select(func.count()).select_from(Kullanici)) == 1


def test_giris_deneme_sinirlari_ortamdan_ayarlanir(monkeypatch):
    from app import create_app
    monkeypatch.setenv("GIRIS_EPOSTA_SINIRI", "3")
    monkeypatch.setenv("GIRIS_PENCERE_DK", "5")
    a = create_app("testing")
    assert a.config["GIRIS_EPOSTA_SINIRI"] == 3 and a.config["GIRIS_PENCERE_DK"] == 5


# ---------- yetki matrisi: GET sayfaları ----------
@pytest.fixture
def senaryo(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi")
    diger = kullanici_olustur(rol="talep_sahibi")
    gonullu = kullanici_olustur()
    yonetici = kullanici_olustur(rol="yonetici")
    aktif = cagri_olustur(olusturan_id=sahip.kullanici_id)
    bekleyen = cagri_olustur(olusturan_id=sahip.kullanici_id, durum="incelemede")
    ids = dict(aktif=aktif.cagri_id, bekleyen=bekleyen.cagri_id)
    istemciler = {
        "anonim": app.test_client(), "gonullu": oturum(app, gonullu), "sahip": oturum(app, sahip),
        "diger": oturum(app, diger), "yonetici": oturum(app, yonetici),
    }
    return istemciler, ids


A, G, S, D, Y = "anonim", "gonullu", "sahip", "diger", "yonetici"
HERKES = {A: 200, G: 200, S: 200, D: 200, Y: 200}
GIRISLI = {A: 302, G: 200, S: 200, D: 200, Y: 200}
GET_MATRISI = [
    ("/", HERKES), ("/kvkk", HERKES), ("/istatistikler", HERKES), ("/saglik", HERKES), ("/giris", {A: 200, G: 302, S: 302, D: 302, Y: 302}),
    ("/parolami-unuttum", HERKES),
    ("/kayit", {A: 200, G: 302, S: 302, D: 302, Y: 302}),
    ("/ilanlar", GIRISLI), ("/ilan/yeni", GIRISLI),
    ("/ilanlarim", GIRISLI), ("/hesap/parola", GIRISLI),
    ("/ilan/{aktif}", GIRISLI), ("/ilan/{bekleyen}", {A: 302, G: 404, S: 200, D: 404, Y: 200}),
    ("/ilan/{bekleyen}/duzenle", {A: 302, G: 404, S: 200, D: 404, Y: 404}),
    ("/ilan/{aktif}/duzenle", {A: 302, G: 404, S: 302, D: 404, Y: 404}),
    ("/ilan/999999", {A: 302, G: 404, S: 404, D: 404, Y: 404}),
    ("/bildirimler", GIRISLI), ("/bagis", GIRISLI), ("/panel", GIRISLI), ("/profil", GIRISLI),
    ("/hesap/sil", {A: 302, G: 200, S: 200, D: 200, Y: 403}), ("/hesap/veri-indir", GIRISLI),
    ("/yonetici", {A: 302, G: 403, S: 403, D: 403, Y: 200}),
    ("/yonetici/ilanlar", {A: 302, G: 403, S: 403, D: 403, Y: 200}),
    ("/yonetici/gunluk", {A: 302, G: 403, S: 403, D: 403, Y: 200}),
]


@pytest.mark.parametrize("url,beklenen", GET_MATRISI, ids=[m[0] for m in GET_MATRISI])
def test_get_yetki_matrisi(senaryo, url, beklenen):
    istemciler, ids = senaryo
    url = url.format(**ids)
    for rol, kod in beklenen.items():
        assert istemciler[rol].get(url).status_code == kod, f"{url} / {rol}"


def test_girise_yonlendirme_next_parametresi_tasir(senaryo):
    istemciler, _ = senaryo
    r = istemciler[A].get("/ilanlar?sehir=Bartın")
    assert r.status_code == 302 and r.headers["Location"].startswith("/giris?next=")


# ---------- yetki matrisi: durum değiştiren istekler ----------
def post(istemci, url, veri=None, sayfa="/profil"):
    if "csrf" in (veri or {}):
        veri = {}
    try:
        return form_gonder(istemci, url, veri or {}, form_sayfasi=sayfa)
    except AssertionError:   # anonim kullanıcıda form sayfası yok → belirteçsiz gönder
        return istemci.post(url, data=veri or {})


def test_post_yetki_matrisi_ilan_kapat(senaryo):
    istemciler, ids = senaryo
    url = f"/ilan/{ids['aktif']}/kapat"
    assert post(istemciler[A], url).status_code in (302, 400)
    assert post(istemciler[G], url, {"islem": "iptal"}).status_code == 403
    assert post(istemciler[D], url, {"islem": "iptal"}).status_code == 403
    db.session.expire_all()
    assert db.session.get(AcilCagri, ids["aktif"]).durum == "aktif"
    assert post(istemciler[S], url, {"islem": "karsilandi"}).status_code == 302
    db.session.expire_all()
    assert db.session.get(AcilCagri, ids["aktif"]).durum == "karsilandi"


@pytest.mark.parametrize("islem,veri", [("onayla", {}), ("reddet", {"gerekce": "Telefon doğrulanamadı"})])
def test_post_yetki_matrisi_moderasyon(senaryo, islem, veri):
    istemciler, ids = senaryo
    url = f"/yonetici/ilan/{ids['bekleyen']}/{islem}"
    assert post(istemciler[A], url, veri).status_code in (302, 400)
    for rol in (G, S, D):
        assert post(istemciler[rol], url, veri).status_code == 403, rol
    db.session.expire_all()
    assert db.session.get(AcilCagri, ids["bekleyen"]).durum == "incelemede"
    assert db.session.scalar(select(func.count()).select_from(YoneticiLog)) == 0
    assert post(istemciler[Y], url, veri).status_code == 302
    db.session.expire_all()
    assert db.session.get(AcilCagri, ids["bekleyen"]).durum == ("aktif" if islem == "onayla" else "reddedildi")
    assert db.session.scalar(select(func.count()).select_from(YoneticiLog)) == 1


def test_post_yetki_matrisi_digerleri(senaryo):
    istemciler, _ = senaryo
    # bildirim okuma / çıkış: girişsiz yönlendirilir
    assert istemciler[A].post("/bildirimler/tumunu-oku").status_code in (302, 400)
    assert istemciler[A].post("/cikis").status_code in (302, 400)
    assert istemciler[A].post("/hesap/sil/onay").status_code in (302, 400)
    assert istemciler[A].post("/bagis/1/sil").status_code in (302, 400)
    # yönetici hesabı kendini silemez
    assert post(istemciler[Y], "/hesap/sil/onay", {"onay_metni": "SIL"}).status_code == 403


def test_post_olmayan_yontemlerle_ulasilamaz(senaryo):
    istemciler, ids = senaryo
    s = istemciler[Y]
    for url in (f"/yonetici/ilan/{ids['bekleyen']}/onayla", f"/ilan/{ids['aktif']}/kapat", "/cikis", "/bildirimler/tumunu-oku"):
        assert s.get(url).status_code == 405, url
    for url in ("/ilanlar", "/panel", "/yonetici", "/hesap/veri-indir"):
        assert s.delete(url).status_code == 405 and s.put(url).status_code == 405, url


def test_bagis_silme_ve_gorme_baskasininkine_kapali(senaryo):
    istemciler, _ = senaryo
    g_kullanici = db.session.scalar(select(Kullanici).where(Kullanici.rol == "gonullu"))
    db.session.add(BagisKaydi(kullanici_id=g_kullanici.kullanici_id, bagis_tarihi=bugun(), bagis_noktasi="GİZLİ-NOKTA"))
    db.session.commit()
    bid = db.session.scalar(select(BagisKaydi.bagis_id))
    for rol in (S, D, Y):
        assert post(istemciler[rol], f"/bagis/{bid}/sil", sayfa="/bagis").status_code == 403, rol
        assert "GİZLİ-NOKTA" not in istemciler[rol].get("/bagis").get_data(as_text=True)
        assert "GİZLİ-NOKTA" not in istemciler[rol].get("/hesap/veri-indir").get_data(as_text=True)


# ---------- güvenlik: XSS ----------
XSS = '<script>alert(1)</script>'
XSS_IMG = '"><img src=x onerror=alert(2)>'


def test_ilan_alanlarindaki_html_kacirilir(app, kullanici_olustur):
    sahip = oturum(app, kullanici_olustur(rol="talep_sahibi"))
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    gonullu = oturum(app, kullanici_olustur())
    r = ilan_gonder(sahip, kurum_adi=XSS, aciklama=XSS_IMG)
    assert r.status_code == 302
    cid = db.session.scalar(select(AcilCagri.cagri_id))
    for istemci, url in ((sahip, f"/ilan/{cid}"), (sahip, "/ilanlarim"), (y, f"/ilan/{cid}"), (y, "/yonetici/ilanlar")):
        html = istemci.get(url).get_data(as_text=True)
        assert XSS not in html and XSS_IMG not in html, url
        assert "&lt;script&gt;" in html or "&lt;" in html
    form_gonder(y, f"/yonetici/ilan/{cid}/onayla", {}, form_sayfasi="/yonetici")
    for url in ("/ilanlar", f"/ilan/{cid}", "/bildirimler"):
        html = gonullu.get(url).get_data(as_text=True)
        assert XSS not in html and "onerror=alert(2)>" not in html.replace("&#34;&gt;&lt;img src=x onerror=alert(2)&gt;", ""), url


def test_profil_ve_bagis_alanlarindaki_html_kacirilir(app, kullanici_olustur):
    k = kullanici_olustur(ad_soyad=XSS)
    s = oturum(app, k)
    form_gonder(s, "/bagis", {"bagis_tarihi": bugun().isoformat(), "bagis_noktasi": XSS, "aciklama_notu": XSS_IMG})
    for url in ("/panel", "/profil", "/bagis", "/bildirimler"):
        html = s.get(url).get_data(as_text=True)
        assert XSS not in html and XSS_IMG not in html, url


def test_filtre_parametreleri_yansitilmaz_veya_kacirilir(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    for url in (f"/ilanlar?sehir={XSS}", f"/ilanlar?kan_grubu={XSS}", f"/ilanlar?sayfa={XSS}", f"/yonetici/gunluk?baslangic={XSS}"):
        r = s.get(url)
        assert r.status_code in (200, 400, 403) and XSS not in r.get_data(as_text=True), url


def test_giris_next_parametresi_dis_siteye_yonlendirmez(app, kullanici_olustur):
    k = kullanici_olustur()
    for hedef in ("https://kotu.example/", "//kotu.example", "/\\kotu.example", "javascript:alert(1)", "http:kotu.example"):
        c = app.test_client()
        r = form_gonder(c, f"/giris?next={hedef}", {"eposta": k.eposta, "sifre": PAROLA}, form_sayfasi="/giris")
        assert r.status_code == 302 and "kotu.example" not in r.headers["Location"] and "javascript" not in r.headers["Location"], hedef


# ---------- güvenlik: SQL enjeksiyonu ----------
SQLI = ["' OR '1'='1", "1; DROP TABLE kullanicilar;--", "' UNION SELECT sifre_hash FROM kullanicilar--", "%' OR 1=1 --"]


def test_sql_enjeksiyonu_girislerde_ise_yaramaz(app, kullanici_olustur):
    k = kullanici_olustur(eposta="gercek@ornek.test")
    for s in SQLI:
        c = app.test_client()
        r = giris_yap(c, s, s)
        assert r.status_code in (400, 401), s           # geçersiz e-posta biçimi veya hatalı giriş
    r = form_gonder(app.test_client(), "/giris", {"eposta": "gercek@ornek.test", "sifre": "' OR '1'='1"})
    assert r.status_code == 401
    assert db.session.scalar(select(func.count()).select_from(Kullanici)) == 1


def test_sql_enjeksiyonu_arama_ve_filtrelerde_ise_yaramaz(app, kullanici_olustur, cagri_olustur):
    s = oturum(app, kullanici_olustur())
    cagri_olustur()
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    for payload in SQLI:
        for url in (f"/ilanlar?sehir={payload}&kan_grubu={payload}&sayfa={payload}", f"/ilan/{payload}"):
            assert s.get(url).status_code in (200, 400, 404), url
        for url in (f"/yonetici/gunluk?islem_turu={payload}&baslangic={payload}", f"/yonetici/ilanlar?durum={payload}"):
            assert y.get(url).status_code in (200, 400), url
    assert db.session.scalar(select(func.count()).select_from(Kullanici)) == 2
    assert db.session.scalar(select(func.count()).select_from(AcilCagri)) == 1


def test_sql_enjeksiyonu_ilan_ve_bagis_formlarinda_veri_olarak_saklanir(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur(rol="talep_sahibi"))
    ilan_gonder(s, kurum_adi="Hastane'); DROP TABLE acil_cagrilar;--", aciklama=SQLI[2])
    c = db.session.scalar(select(AcilCagri))
    assert c.kurum_adi == "Hastane'); DROP TABLE acil_cagrilar;--" and c.aciklama == SQLI[2]


# ---------- güvenlik: CSRF, başlıklar, çerezler ----------
CSRF_KORUMALI = [
    "/giris", "/kayit", "/profil", "/bagis", "/ilan/yeni", "/hesap/sil", "/hesap/parola", "/hesap/sil/onay", "/cikis", "/bildirimler/tumunu-oku",
]


@pytest.mark.parametrize("url", CSRF_KORUMALI)
def test_csrf_belirtecsiz_post_reddedilir(senaryo, url):
    istemciler, _ = senaryo
    kod = istemciler[S].post(url, data={"eposta": "a@b.c", "sifre": PAROLA, "onay_metni": "SIL"}).status_code
    assert kod == 400, url
    assert istemciler[S].get("/panel").status_code == 200     # oturum bozulmadı / hesap silinmedi


def test_csrf_yanlis_belirteci_reddeder_ve_moderasyon_korumali(senaryo):
    istemciler, ids = senaryo
    y = istemciler[Y]
    for url in (f"/yonetici/ilan/{ids['bekleyen']}/onayla", f"/yonetici/ilan/{ids['bekleyen']}/reddet", f"/ilan/{ids['aktif']}/kapat",
                f"/ilan/{ids['bekleyen']}/duzenle", f"/ilan/{ids['aktif']}/yardim"):
        assert y.post(url, data={"csrf_token": "sahte", "gerekce": "yeterince uzun"}).status_code == 400, url
    db.session.expire_all()
    assert db.session.get(AcilCagri, ids["bekleyen"]).durum == "incelemede"


def test_guvenlik_basliklari_her_yanitta(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    for url in ("/", "/giris", "/panel", "/ilanlar", "/yok-boyle-sayfa"):
        r = s.get(url)
        assert r.headers["X-Content-Type-Options"] == "nosniff", url
        assert r.headers["X-Frame-Options"] in ("DENY", "SAMEORIGIN"), url
        csp = r.headers["Content-Security-Policy"]
        assert "default-src 'self'" in csp and "frame-ancestors 'none'" in csp and "form-action 'self'" in csp
        assert "unsafe-inline" not in csp and "unsafe-eval" not in csp and "http:" not in csp   # satır içi betik yok, CDN yok
        assert "Referrer-Policy" in r.headers and "Permissions-Policy" in r.headers
        assert "Strict-Transport-Security" not in r.headers     # HTTP'de gönderilmez (yalnızca güvenli çerez modunda)


def test_oturum_cerezi_bayraklari(app, kullanici_olustur):
    k = kullanici_olustur()
    cerez = giris_yap(app.test_client(), k.eposta).headers.get("Set-Cookie", "")
    assert "HttpOnly" in cerez and "SameSite=Lax" in cerez


def test_uretim_yapilandirmasi_guvenli_varsayilanlar(monkeypatch):
    from app import create_app
    from app.config import build_config

    monkeypatch.setenv("SECRET_KEY", "u" * 48)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    cfg = build_config("production")
    assert cfg["SESSION_COOKIE_SECURE"] is True and cfg["SESSION_COOKIE_HTTPONLY"] is True
    assert cfg["SESSION_COOKIE_SAMESITE"] == "Lax" and cfg["PASSWORD_HASH_ITERATIONS"] >= 600_000
    assert cfg["PERMANENT_SESSION_LIFETIME"] <= timedelta(minutes=30) and "TESTING" not in cfg
    a = create_app("production")
    r = a.test_client().get("/saglik", base_url="https://alan.example")
    assert "max-age=31536000" in r.headers["Strict-Transport-Security"]
    assert "Secure" in a.test_client().get("/giris").headers.get("Set-Cookie", "Secure")  # çerez açılırsa Secure


def test_uretimde_zayif_gizli_anahtar_ile_baslamaz(monkeypatch):
    from app import create_app

    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
    monkeypatch.setenv("SECRET_KEY", "kisa")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")


def test_parolalar_sayfalarda_ve_dokumde_gorunmez(app, kullanici_olustur):
    k = kullanici_olustur(eposta="gizli@ornek.test")
    s = oturum(app, k)
    db.session.expire_all()
    ozet = db.session.scalar(select(Kullanici.sifre_hash))
    assert ozet.startswith("pbkdf2:sha256:") and PAROLA not in ozet
    for url in ("/panel", "/profil", "/hesap/veri-indir", "/hesap/sil"):
        govde = s.get(url).get_data(as_text=True)
        assert ozet not in govde and PAROLA not in govde, url


def test_cok_buyuk_istek_reddedilir(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur(rol="talep_sahibi"))
    r = s.post("/ilan/yeni", data={"aciklama": "x" * 200_000, "csrf_token": csrf_al(s, "/ilan/yeni")})
    assert r.status_code == 413


def test_hata_sayfalari_ic_ayrinti_sizdirmaz(app, kullanici_olustur):
    s = oturum(app, kullanici_olustur())
    for url, kod in (("/yok", 404), ("/ilan/1", 404), ("/yonetici", 403)):
        r = s.get(url)
        govde = r.get_data(as_text=True)
        assert r.status_code == kod and "Traceback" not in govde and "sqlalchemy" not in govde.lower() and "/home/" not in govde


def test_guvenilir_proxy_ayari_istemci_ip_sini_belirler(app, kullanici_olustur):
    from app import create_app

    # Varsayılan (0): X-Forwarded-For yok sayılır → sahte başlıkla IP sınırı atlatılamaz
    c = app.test_client()
    for i in range(6):
        giris_yap(c, "p@ornek.test", "YanlisParola1")
    ham = db.session.execute(text("SELECT count(*) FROM giris_denemeleri WHERE anahtar = 'ip:127.0.0.1'")).scalar()
    assert ham == 5      # 6. deneme sınır nedeniyle sayılmadan reddedildi
    r = c.post("/giris", headers={"X-Forwarded-For": "203.0.113.9"}, data={"eposta": "p@ornek.test", "sifre": "x", "csrf_token": csrf_al(c)})
    assert r.status_code == 429          # aynı e-posta zaten sınırda; başlık işe yaramadı
    # 1 güvenilir vekil: son X-Forwarded-For değeri istemci IP'si sayılır
    a2 = create_app("testing", {"GUVENILIR_PROXY_SAYISI": 1, "SQLALCHEMY_DATABASE_URI": app.config["SQLALCHEMY_DATABASE_URI"]})
    c2 = a2.test_client()
    with a2.app_context():
        pass
    c2.post("/giris", headers={"X-Forwarded-For": "203.0.113.9"},
            data={"eposta": "q@ornek.test", "sifre": "x", "csrf_token": csrf_al(c2)})
    anahtarlar = db.session.execute(text("SELECT anahtar FROM giris_denemeleri")).scalars().all()
    assert "ip:203.0.113.9" in anahtarlar
