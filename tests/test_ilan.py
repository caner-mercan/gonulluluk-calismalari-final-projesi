"""Faz 3: ilan yaşam döngüsü, moderasyon, süre sonu, denetim günlüğü."""
from datetime import timedelta

import pytest
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import DBAPIError

from app.extensions import db
from app.ilan import servis
from app.ilan.servis import GECISLER, GecisHatasi, IlanHatasi
from app.models import AcilCagri, Kullanici, YoneticiLog, utcnow
from app.sabitler import CAGRI_DURUMLARI
from conftest import form_gonder, ilan_gonder, oturum

DURUMLAR = list(CAGRI_DURUMLARI)


def cagri_getir(cid):
    db.session.expire_all()
    return db.session.get(AcilCagri, cid)


def loglar():
    db.session.expire_all()
    return db.session.scalars(select(YoneticiLog).order_by(YoneticiLog.log_id)).all()


# ---------- durum makinesi (B3-01) ----------
@pytest.mark.parametrize("eski", DURUMLAR)
@pytest.mark.parametrize("yeni", DURUMLAR)
def test_durum_gecisi_yalniz_izinliler(app, cagri_olustur, eski, yeni):
    c = cagri_olustur(durum=eski)
    if yeni in GECISLER[eski]:
        servis.gecis_yap(c, yeni)
        assert cagri_getir(c.cagri_id).durum == yeni
    else:
        with pytest.raises(GecisHatasi):
            servis.gecis_yap(c, yeni)
        assert cagri_getir(c.cagri_id).durum == eski


def test_nihai_durumlar_degismez():
    for nihai in ("reddedildi", "karsilandi", "iptal", "suresi_doldu"):
        assert GECISLER[nihai] == set()


def test_gecis_tablosu_butun_durumlari_kapsar():
    assert set(GECISLER) == set(CAGRI_DURUMLARI)
    assert all(hedef <= set(CAGRI_DURUMLARI) for hedef in GECISLER.values())


def test_eszamanli_ikinci_gecis_basarisiz_olur(app, cagri_olustur):
    """İki yönetici aynı anda işlem yaparsa yalnızca biri kazanır (koşullu UPDATE)."""
    c = cagri_olustur(durum="incelemede")
    assert c.durum == "incelemede"  # bu yöneticinin gördüğü (sonradan bayatlayan) durum
    tablo = AcilCagri.__table__
    # Diğer yönetici araya girip ilanı onaylıyor (ORM nesnesini güncellemeyen tablo düzeyinde UPDATE)
    db.session.execute(update(tablo).where(tablo.c.cagri_id == c.cagri_id).values(durum="aktif"))
    assert c.durum == "incelemede"
    with pytest.raises(GecisHatasi, match="başka bir işlemle"):
        servis.gecis_yap(c, "reddedildi")
    assert cagri_getir(c.cagri_id).durum == "aktif"


# ---------- ilan oluşturma (UC-07) ----------
def test_ilan_formu_uyarilari_gorunur(app, client, kullanici_olustur):
    k = kullanici_olustur(rol="talep_sahibi")
    c = oturum(app, k)
    html = c.get("/ilan/yeni").get_data(as_text=True)
    assert "Hasta adı, tanı veya T.C. kimlik numarası yazma" in html
    assert "tıbbi karar vermez" in html and "yönetici tarafından incelenir" in html
    assert 'name="gecerlilik_saat"' in html


def test_ilan_incelemede_kaydedilir(app, kullanici_olustur):
    k = kullanici_olustur(rol="talep_sahibi")
    r = ilan_gonder(oturum(app, k))
    assert r.status_code == 302 and r.headers["Location"].endswith("/ilanlarim")
    c = db.session.scalar(select(AcilCagri))
    assert c.durum == "incelemede" and c.olusturan_id == k.kullanici_id
    sure = c.son_gecerlilik - c.olusturma_tarihi
    assert timedelta(hours=23, minutes=59) < sure < timedelta(hours=24, minutes=1)


@pytest.mark.parametrize("degisiklik", [
    dict(onay=None), dict(kurum_adi=""), dict(kan_grubu="Z+"), dict(sehir="Atlantis"),
    dict(iletisim=""), dict(iletisim="abc!!"), dict(gecerlilik_saat="100"), dict(gecerlilik_saat="0"),
    dict(aciklama="TC 12345678901 olan hasta"), dict(aciklama="x" * 501),
])
def test_gecersiz_ilan_reddedilir(app, kullanici_olustur, degisiklik):
    k = kullanici_olustur(rol="talep_sahibi")
    assert ilan_gonder(oturum(app, k), **degisiklik).status_code == 400
    assert db.session.scalar(select(func.count()).select_from(AcilCagri)) == 0


def test_giris_yapan_herkes_ilan_acabilir(app, kullanici_olustur):
    assert app.test_client().get("/ilan/yeni").status_code == 302
    for rol in ("gonullu", "talep_sahibi", "yonetici"):
        c = oturum(app, kullanici_olustur(rol=rol))
        assert "İlan Ver" in c.get("/panel").get_data(as_text=True)
        assert ilan_gonder(c).status_code == 302
    # kim açarsa açsın onaysız yayınlanmaz
    assert set(db.session.scalars(select(AcilCagri.durum))) == {"incelemede"}


def test_suresi_dolan_ilanlar_yeni_ilani_engellemez(app, kullanici_olustur, cagri_olustur):
    """Süre sonu görevi çalışmasa bile süresi dolanlar ne sınıra ne mükerrer denetimine takılır."""
    k = kullanici_olustur()
    simdi = utcnow()
    for durum in ("aktif", "aktif", "incelemede"):
        cagri_olustur(olusturan_id=k.kullanici_id, durum=durum,
                      olusturma_tarihi=simdi - timedelta(days=3), son_gecerlilik=simdi - timedelta(days=2))
    assert ilan_gonder(oturum(app, k)).status_code == 302


@pytest.mark.parametrize("numara", ["0555 111 22 33", "+90 (555) 111-22-33", "0378 000 00 00", "5551112233"])
def test_aciklamaya_telefon_yazilinca_dogru_mesaj(app, kullanici_olustur, numara):
    r = ilan_gonder(oturum(app, kullanici_olustur()), aciklama=f"Ulaşmak için {numara}")
    html = r.get_data(as_text=True)
    assert r.status_code == 400 and "iletişim telefonu alanına yaz" in html
    assert "kimlik numarası gibi" not in html


def test_acik_ilan_siniri_ve_mukerrer_engeli(app, kullanici_olustur):
    k = kullanici_olustur(rol="talep_sahibi")
    c = oturum(app, k)
    assert ilan_gonder(c, kurum_adi="Hastane 1").status_code == 302
    r = ilan_gonder(c, kurum_adi="  hastane 1 ")  # aynı kurum/şehir/kan, büyük-küçük harf ve boşluk farkı
    assert r.status_code == 400 and "zaten açık bir ilanın var" in r.get_data(as_text=True)
    assert ilan_gonder(c, kurum_adi="Hastane 2").status_code == 302
    assert ilan_gonder(c, kurum_adi="Hastane 3").status_code == 302
    r = ilan_gonder(c, kurum_adi="Hastane 4")
    assert r.status_code == 400 and "en fazla 3 açık ilan" in r.get_data(as_text=True)
    assert db.session.scalar(select(func.count()).select_from(AcilCagri)) == 3


# ---------- moderasyon (UC-08) ----------
def test_onay_kuyrugu_yalniz_yonetici(app, kullanici_olustur, cagri_olustur):
    cagri_olustur(durum="incelemede")
    assert app.test_client().get("/yonetici/ilanlar").status_code == 302
    for rol in ("gonullu", "talep_sahibi"):
        assert oturum(app, kullanici_olustur(rol=rol)).get("/yonetici/ilanlar").status_code == 403


def test_kuyrukta_bekleyenler_gorunur_onaylanmayan_aktif_listede_yok(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi")
    c = cagri_olustur(durum="incelemede", olusturan_id=sahip.kullanici_id, kurum_adi="Bekleyen Hastane")
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    assert "Bekleyen Hastane" in y.get("/yonetici/ilanlar").get_data(as_text=True)
    g = oturum(app, kullanici_olustur())
    assert "Bekleyen Hastane" not in g.get("/ilanlar").get_data(as_text=True)
    assert g.get(f"/ilan/{c.cagri_id}").status_code == 404  # yayında değil: varlığı sızmaz


def test_onay_ilani_aktif_yapar_ve_gunluge_yazar(app, kullanici_olustur, cagri_olustur):
    yon = kullanici_olustur(rol="yonetici")
    c = cagri_olustur(durum="incelemede", kurum_adi="Onay Hastanesi")
    y = oturum(app, yon)
    r = form_gonder(y, f"/yonetici/ilan/{c.cagri_id}/onayla", {}, form_sayfasi="/yonetici/ilanlar")
    assert r.status_code == 302
    assert cagri_getir(c.cagri_id).durum == "aktif"
    (log,) = loglar()
    assert (log.islem_turu, log.yonetici_id, log.hedef_cagri_id) == ("ONAYLA", yon.kullanici_id, c.cagri_id)
    g = oturum(app, kullanici_olustur())
    assert "Onay Hastanesi" in g.get("/ilanlar").get_data(as_text=True)


def test_red_gerekcesiz_olmaz(app, kullanici_olustur, cagri_olustur):
    c = cagri_olustur(durum="incelemede")
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    for gerekce in ("", "   ", "kısa"):
        r = form_gonder(y, f"/yonetici/ilan/{c.cagri_id}/reddet", {"gerekce": gerekce}, form_sayfasi="/yonetici/ilanlar")
        assert r.status_code in (302, 303)
    assert cagri_getir(c.cagri_id).durum == "incelemede" and loglar() == []


def test_red_gerekceli_calisir_sahibi_gerekceyi_gorur(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi")
    c = cagri_olustur(durum="incelemede", olusturan_id=sahip.kullanici_id)
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    form_gonder(y, f"/yonetici/ilan/{c.cagri_id}/reddet", {"gerekce": "Kurum ve şehir uyumsuz"}, form_sayfasi="/yonetici/ilanlar")
    g = cagri_getir(c.cagri_id)
    assert g.durum == "reddedildi" and g.ret_gerekcesi == "Kurum ve şehir uyumsuz"
    (log,) = loglar()
    assert log.islem_turu == "REDDET" and "uyumsuz" in log.islem_detayi
    html = oturum(app, sahip).get("/ilanlarim").get_data(as_text=True)
    assert "Red gerekçesi" in html and "Kurum ve şehir uyumsuz" in html


def test_ikinci_onay_hata_verir_tek_gunluk_kaydi(app, kullanici_olustur, cagri_olustur):
    c = cagri_olustur(durum="incelemede")
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    for _ in range(2):
        form_gonder(y, f"/yonetici/ilan/{c.cagri_id}/onayla", {}, form_sayfasi="/yonetici")
    assert cagri_getir(c.cagri_id).durum == "aktif" and len(loglar()) == 1


def test_suresi_gecmis_bekleyen_ilan_onaylanamaz(app, kullanici_olustur, cagri_olustur):
    simdi = utcnow()
    c = cagri_olustur(durum="incelemede", olusturma_tarihi=simdi - timedelta(hours=30), son_gecerlilik=simdi - timedelta(hours=1))
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    form_gonder(y, f"/yonetici/ilan/{c.cagri_id}/onayla", {}, form_sayfasi="/yonetici")
    assert cagri_getir(c.cagri_id).durum == "suresi_doldu" and loglar() == []


def test_yonetici_olmayan_onaylayamaz(app, kullanici_olustur, cagri_olustur):
    c = cagri_olustur(durum="incelemede")
    for rol in ("gonullu", "talep_sahibi"):
        k = oturum(app, kullanici_olustur(rol=rol))
        assert form_gonder(k, f"/yonetici/ilan/{c.cagri_id}/onayla", {}, form_sayfasi="/panel").status_code == 403
        assert form_gonder(k, f"/yonetici/ilan/{c.cagri_id}/reddet", {"gerekce": "deneme gerekçe"}, form_sayfasi="/panel").status_code == 403
    assert cagri_getir(c.cagri_id).durum == "incelemede"


# ---------- ilanlarım / kapatma (UC-09, F-12) ----------
def test_kullanici_yalniz_kendi_ilanlarini_gorur(app, kullanici_olustur, cagri_olustur):
    a, b = kullanici_olustur(rol="talep_sahibi"), kullanici_olustur(rol="talep_sahibi")
    cagri_olustur(olusturan_id=a.kullanici_id, kurum_adi="A nın Hastanesi")
    cagri_olustur(olusturan_id=b.kullanici_id, kurum_adi="B nin Hastanesi")
    html = oturum(app, a).get("/ilanlarim").get_data(as_text=True)
    assert "A nın Hastanesi" in html and "B nin Hastanesi" not in html


def test_ilanlarim_her_rolde_acilir_girissiz_acilmaz(app, kullanici_olustur):
    assert app.test_client().get("/ilanlarim").status_code == 302
    for rol in ("gonullu", "yonetici"):
        assert oturum(app, kullanici_olustur(rol=rol)).get("/ilanlarim").status_code == 200


def test_sahibi_ilani_karsilandi_ve_iptal_yapar(app, kullanici_olustur, cagri_olustur):
    k = kullanici_olustur(rol="talep_sahibi")
    c1, c2 = cagri_olustur(olusturan_id=k.kullanici_id), cagri_olustur(olusturan_id=k.kullanici_id, kurum_adi="İkinci")
    s = oturum(app, k)
    form_gonder(s, f"/ilan/{c1.cagri_id}/kapat", {"islem": "karsilandi"}, form_sayfasi="/ilanlarim")
    form_gonder(s, f"/ilan/{c2.cagri_id}/kapat", {"islem": "iptal"}, form_sayfasi="/ilanlarim")
    assert cagri_getir(c1.cagri_id).durum == "karsilandi" and cagri_getir(c2.cagri_id).durum == "iptal"
    assert loglar() == []  # sahibin işlemleri yonetici_log'a yazılmaz (tablo yalnız yönetici içindir)


def test_baskasinin_ilanini_kapatma_403(app, kullanici_olustur, cagri_olustur):
    sahip, diger = kullanici_olustur(rol="talep_sahibi"), kullanici_olustur(rol="talep_sahibi")
    c = cagri_olustur(olusturan_id=sahip.kullanici_id)
    g = oturum(app, diger)
    assert form_gonder(g, f"/ilan/{c.cagri_id}/kapat", {"islem": "iptal"}, form_sayfasi="/ilanlarim").status_code == 403
    gonullu = oturum(app, kullanici_olustur())
    assert form_gonder(gonullu, f"/ilan/{c.cagri_id}/kapat", {"islem": "iptal"}, form_sayfasi="/panel").status_code == 403
    assert cagri_getir(c.cagri_id).durum == "aktif"


def test_gecersiz_kapatma_islemleri(app, kullanici_olustur, cagri_olustur):
    k = kullanici_olustur(rol="talep_sahibi")
    bekleyen = cagri_olustur(olusturan_id=k.kullanici_id, durum="incelemede")
    s = oturum(app, k)
    form_gonder(s, f"/ilan/{bekleyen.cagri_id}/kapat", {"islem": "karsilandi"}, form_sayfasi="/ilanlarim")  # onaysız ilan karşılanmış olamaz
    form_gonder(s, f"/ilan/{bekleyen.cagri_id}/kapat", {"islem": "sil"}, form_sayfasi="/ilanlarim")
    assert cagri_getir(bekleyen.cagri_id).durum == "incelemede"


def test_yonetici_baskasinin_ilanini_iptal_eder_ve_loglanir(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi")
    c = cagri_olustur(olusturan_id=sahip.kullanici_id)
    yon = kullanici_olustur(rol="yonetici")
    y = oturum(app, yon)
    assert form_gonder(y, f"/ilan/{c.cagri_id}/kapat", {"islem": "karsilandi"}, form_sayfasi="/yonetici/ilanlar").status_code == 403
    form_gonder(y, f"/ilan/{c.cagri_id}/kapat", {"islem": "iptal"}, form_sayfasi="/yonetici/ilanlar")
    assert cagri_getir(c.cagri_id).durum == "iptal"
    (log,) = loglar()
    assert log.islem_turu == "IPTAL_ET" and log.yonetici_id == yon.kullanici_id


# ---------- süre sonu (UC-10) ----------
def test_suresi_gecmis_ilan_hicbir_listede_cikmaz(app, kullanici_olustur, cagri_olustur):
    simdi = utcnow()
    k = kullanici_olustur()
    sahip = kullanici_olustur(rol="talep_sahibi")
    c = cagri_olustur(kurum_adi="Eski Hastane", olusturan_id=sahip.kullanici_id,
                      olusturma_tarihi=simdi - timedelta(hours=30), son_gecerlilik=simdi - timedelta(minutes=1))
    cagri_olustur(kurum_adi="Güncel Hastane")
    # durum hâlâ 'aktif' (süre sonu işi henüz çalışmadı) ama hiçbir yerde görünmemeli
    g = oturum(app, k)
    html = g.get("/ilanlar").get_data(as_text=True)
    assert "Güncel Hastane" in html and "Eski Hastane" not in html
    assert ">1 <span" in app.test_client().get("/").get_data(as_text=True)
    assert g.get(f"/ilan/{c.cagri_id}").status_code == 404


def test_expire_calls_komutu(app, cagri_olustur):
    simdi = utcnow()
    c = cagri_olustur(olusturma_tarihi=simdi - timedelta(hours=30), son_gecerlilik=simdi - timedelta(hours=1))
    sonuc = app.test_cli_runner().invoke(args=["expire-calls"])
    assert sonuc.exit_code == 0 and "1 ilan" in sonuc.output
    assert cagri_getir(c.cagri_id).durum == "suresi_doldu"


def test_ana_sayfa_ve_panel_suresi_dolani_saymaz(app, kullanici_olustur, cagri_olustur):
    simdi = utcnow()
    cagri_olustur(olusturma_tarihi=simdi - timedelta(hours=30), son_gecerlilik=simdi - timedelta(minutes=1))
    assert "Şu an aktif ilan yok" in app.test_client().get("/").get_data(as_text=True)


# ---------- denetim günlüğü (UC-12, F-11) ----------
def _log_ekle(yonetici_id, tur, detay="x", zaman=None):
    kayit = YoneticiLog(yonetici_id=yonetici_id, islem_turu=tur, islem_detayi=detay)
    if zaman:
        kayit.islem_tarihi = zaman
    db.session.add(kayit)
    db.session.commit()


def test_gunluk_yalniz_yonetici_gorur(app, kullanici_olustur):
    assert app.test_client().get("/yonetici/gunluk").status_code == 302
    for rol in ("gonullu", "talep_sahibi"):
        assert oturum(app, kullanici_olustur(rol=rol)).get("/yonetici/gunluk").status_code == 403
    assert oturum(app, kullanici_olustur(rol="yonetici")).get("/yonetici/gunluk").status_code == 200


def test_gunluk_filtreleri(app, kullanici_olustur):
    yon = kullanici_olustur(rol="yonetici")
    _log_ekle(yon.kullanici_id, "ONAYLA", "onay-kaydi", utcnow() - timedelta(days=10))
    _log_ekle(yon.kullanici_id, "REDDET", "red-kaydi", utcnow())
    y = oturum(app, yon)
    tumu = y.get("/yonetici/gunluk").get_data(as_text=True)
    assert "onay-kaydi" in tumu and "red-kaydi" in tumu
    sadece_red = y.get("/yonetici/gunluk?islem_turu=REDDET").get_data(as_text=True)
    assert "red-kaydi" in sadece_red and "onay-kaydi" not in sadece_red
    bugun_ = utcnow().date().isoformat()
    son = y.get(f"/yonetici/gunluk?baslangic={bugun_}").get_data(as_text=True)
    assert "red-kaydi" in son and "onay-kaydi" not in son
    eski = y.get(f"/yonetici/gunluk?bitis={(utcnow() - timedelta(days=5)).date().isoformat()}").get_data(as_text=True)
    assert "onay-kaydi" in eski and "red-kaydi" not in eski
    assert y.get("/yonetici/gunluk?islem_turu=SALDIRI&baslangic=bozuk").status_code == 200  # geçersiz filtre yok sayılır


def test_gunluk_salt_okunur(app, kullanici_olustur):
    y = oturum(app, kullanici_olustur(rol="yonetici"))
    for yontem in (y.post, y.put, y.delete, y.patch):
        assert yontem("/yonetici/gunluk").status_code in (400, 405)
    html = y.get("/yonetici/gunluk").get_data(as_text=True)
    assert "<form method=\"post\"" not in html.split("</nav>", 1)[1].split("</main>")[0].replace('action="/cikis"', "")


def test_gunluk_veritabaninda_degistirilemez(app, kullanici_olustur):
    yon = kullanici_olustur(rol="yonetici")
    _log_ekle(yon.kullanici_id, "ONAYLA")
    with pytest.raises(DBAPIError):
        db.session.execute(update(YoneticiLog).values(islem_detayi="oynama"))
        db.session.commit()
    db.session.rollback()
    with pytest.raises(DBAPIError):
        db.session.execute(delete(YoneticiLog))
        db.session.commit()
    db.session.rollback()


def test_yonetici_ilan_detayini_ve_gerekceyi_gorur(app, kullanici_olustur, cagri_olustur):
    c = cagri_olustur(durum="reddedildi", ret_gerekcesi="K3 ihlali", iletisim="0555 111 22 33")
    html = oturum(app, kullanici_olustur(rol="yonetici")).get(f"/ilan/{c.cagri_id}").get_data(as_text=True)
    assert "K3 ihlali" in html and "0555 111 22 33" in html
