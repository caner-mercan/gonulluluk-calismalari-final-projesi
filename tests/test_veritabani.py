"""Veri katmanı testleri: SQLite ve PostgreSQL'de aynı koşar (TEST_DATABASE_URL ile seçilir)."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app import create_app
from app.config import normalize_db_url, validate_production
from app.extensions import db
from app.models import AcilCagri, BagisKaydi, Bildirim, Kullanici, YoneticiLog, utcnow
from app.sabitler import ILLER
from app.services import eslesen_gonullulere_bildir, log_yaz, suresi_dolanlari_kapat

KOK = Path(__file__).resolve().parent.parent
SQLITE_MI = lambda: db.engine.dialect.name == "sqlite"  # noqa: E731


def hata_bekle(islem):
    """Veritabanı kısıtı ihlali: SQLite IntegrityError, PostgreSQL farklı alt sınıflar verir."""
    with pytest.raises(DBAPIError):
        islem()
        db.session.commit()
    db.session.rollback()


# ---------- şema ve kısıtlar ----------
def test_bes_tablo_olusuyor(app):
    from sqlalchemy import inspect

    tablolar = set(inspect(db.engine).get_table_names())
    assert {"kullanicilar", "acil_cagrilar", "bildirimler", "bagis_kayitlari", "yonetici_log"} <= tablolar


def test_model_semasi_referans_sql_ile_ayni(app):
    if not SQLITE_MI():
        pytest.skip("Referans şema SQLite içindir; PostgreSQL şeması migration testiyle doğrulanır")
    modelden = _sqlite_sema(db.engine.raw_connection().driver_connection)
    ref = sqlite3.connect(":memory:")
    ref.execute("PRAGMA foreign_keys = ON")
    ref.executescript((KOK / "db" / "kandostum_schema_referans.sql").read_text(encoding="utf-8"))
    assert modelden == _sqlite_sema(ref)


def _sqlite_sema(con):
    sema = {}
    tablolar = [
        r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "AND name NOT IN ('alembic_version', 'giris_denemeleri') ORDER BY name"  # giris_denemeleri: Sprint-1 sonrası ek tablo (Faz 6)
        )
    ]
    for t in tablolar:
        # Birincil anahtar sütunu her zaman NOT NULL sayılır (SQLite INTEGER PRIMARY KEY için bayrağı 0 gösterir)
        sutunlar = [(r[1], r[2].upper(), 1 if r[5] else r[3], r[5]) for r in con.execute(f"PRAGMA table_info({t})")]
        fk = sorted((r[3], r[2], r[4], r[6].upper()) for r in con.execute(f"PRAGMA foreign_key_list({t})"))
        indeks, benzersiz = [], []
        for r in con.execute(f"PRAGMA index_list({t})"):
            kolonlar = tuple(c[2] for c in con.execute(f"PRAGMA index_info('{r[1]}')"))
            if r[3] == "u":
                benzersiz.append(kolonlar)
            elif r[3] == "c":
                indeks.append((r[1], kolonlar))
        otoinc = "AUTOINCREMENT" in con.execute(
            "SELECT sql FROM sqlite_master WHERE name=?", (t,)).fetchone()[0].upper()
        sema[t] = dict(
            sutunlar=sutunlar, fk=fk, indeks=sorted(indeks), benzersiz=sorted(benzersiz), otoinc=otoinc
        )
    sema["_tetikleyiciler"] = sorted(
        r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='trigger'")
    )
    return sema


def test_kan_grubu_kisiti(app, kullanici_olustur):
    hata_bekle(lambda: kullanici_olustur(kan_grubu="X+"))
    hata_bekle(lambda: kullanici_olustur(kan_grubu="a+"))


def test_rol_ve_durum_ve_kanal_kisitlari(app, kullanici_olustur, cagri_olustur):
    hata_bekle(lambda: kullanici_olustur(rol="superadmin"))
    hata_bekle(lambda: cagri_olustur(durum="bilinmeyen"))
    k = kullanici_olustur()
    c = cagri_olustur()
    hata_bekle(lambda: db.session.add(Bildirim(kullanici_id=k.kullanici_id, cagri_id=c.cagri_id, kanal="SMS")))


def test_gecerlilik_olusturmadan_sonra_olmali(app, cagri_olustur):
    simdi = utcnow()
    hata_bekle(lambda: cagri_olustur(olusturma_tarihi=simdi, son_gecerlilik=simdi))
    hata_bekle(lambda: cagri_olustur(olusturma_tarihi=simdi, son_gecerlilik=simdi - timedelta(hours=1)))


def test_eposta_benzersiz(app, kullanici_olustur):
    kullanici_olustur(eposta="ayni@ornek.test")
    hata_bekle(lambda: kullanici_olustur(eposta="ayni@ornek.test"))


def test_ayni_kullaniciya_ayni_ilan_icin_tek_bildirim(app, kullanici_olustur, cagri_olustur):
    k, c = kullanici_olustur(), cagri_olustur()
    db.session.add(Bildirim(kullanici_id=k.kullanici_id, cagri_id=c.cagri_id))
    db.session.commit()
    hata_bekle(lambda: db.session.add(Bildirim(kullanici_id=k.kullanici_id, cagri_id=c.cagri_id)))


# ---------- yabancı anahtar davranışları ----------
def test_kullanici_silinince_bildirim_ve_bagis_silinir_ilan_sahipsiz_kalir(app, kullanici_olustur, cagri_olustur):
    k = kullanici_olustur()
    c = cagri_olustur(olusturan_id=k.kullanici_id)
    db.session.add_all([
        Bildirim(kullanici_id=k.kullanici_id, cagri_id=c.cagri_id),
        BagisKaydi(kullanici_id=k.kullanici_id, bagis_tarihi=date(2026, 9, 1)),
    ])
    db.session.commit()
    cid = c.cagri_id
    db.session.execute(delete(Kullanici).where(Kullanici.kullanici_id == k.kullanici_id))
    db.session.commit()
    db.session.expire_all()
    assert db.session.scalar(select(func.count()).select_from(Bildirim)) == 0
    assert db.session.scalar(select(func.count()).select_from(BagisKaydi)) == 0
    assert db.session.get(AcilCagri, cid).olusturan_id is None


def test_log_kaydi_olan_yonetici_silinemez(app, kullanici_olustur):
    y = kullanici_olustur(rol="yonetici")
    log_yaz(y.kullanici_id, "ONAYLA", detay="deneme")
    db.session.commit()
    hata_bekle(lambda: db.session.execute(delete(Kullanici).where(Kullanici.kullanici_id == y.kullanici_id)))


# ---------- salt-ekleme günlüğü ----------
def _log_hazirla(kullanici_olustur, cagri_olustur):
    y = kullanici_olustur(rol="yonetici")
    c = cagri_olustur()
    log = log_yaz(y.kullanici_id, "ONAYLA", hedef_cagri_id=c.cagri_id, detay="ilk")
    db.session.commit()
    return y, c, log.log_id


def test_log_guncellenemez(app, kullanici_olustur, cagri_olustur):
    _, _, lid = _log_hazirla(kullanici_olustur, cagri_olustur)
    hata_bekle(lambda: db.session.execute(
        update(YoneticiLog).where(YoneticiLog.log_id == lid).values(islem_detayi="değişti")))
    hata_bekle(lambda: db.session.execute(
        update(YoneticiLog).where(YoneticiLog.log_id == lid).values(islem_turu="REDDET")))


def test_log_silinemez(app, kullanici_olustur, cagri_olustur):
    _, _, lid = _log_hazirla(kullanici_olustur, cagri_olustur)
    hata_bekle(lambda: db.session.execute(delete(YoneticiLog).where(YoneticiLog.log_id == lid)))


def test_ilan_silinince_log_satiri_kalir_hedef_bosalir(app, kullanici_olustur, cagri_olustur):
    """Tek izinli değişiklik: FK kuralı (SET NULL) hedef_cagri_id'yi boşaltır, satır korunur."""
    _, c, lid = _log_hazirla(kullanici_olustur, cagri_olustur)
    db.session.execute(delete(AcilCagri).where(AcilCagri.cagri_id == c.cagri_id))
    db.session.commit()
    db.session.expire_all()
    log = db.session.get(YoneticiLog, lid)
    assert log is not None and log.hedef_cagri_id is None and log.islem_detayi == "ilk"


# ---------- eşleştirme (UC-13) ve süre sonu (UC-10) ----------
def test_eslestirme_yalniz_uygun_kisilere(app, kullanici_olustur, cagri_olustur):
    sahip = kullanici_olustur(rol="talep_sahibi")
    evet1 = kullanici_olustur()
    evet2 = kullanici_olustur(rol="talep_sahibi")
    kullanici_olustur(bildirim_izni=False)           # izin yok
    kullanici_olustur(aktif_mi=False)                 # pasif hesap
    kullanici_olustur(kan_grubu="0+")                 # farklı kan grubu
    kullanici_olustur(sehir="Zonguldak")              # farklı şehir
    kullanici_olustur(rol="yonetici")                 # rol uygun değil
    c = cagri_olustur(olusturan_id=sahip.kullanici_id)
    assert eslesen_gonullulere_bildir(c.cagri_id) == 2
    db.session.commit()
    alicilar = set(db.session.scalars(select(Bildirim.kullanici_id)))
    assert alicilar == {evet1.kullanici_id, evet2.kullanici_id}
    assert sahip.kullanici_id not in alicilar


def test_eslestirme_tekrar_calisinca_mukerrer_uretmez(app, kullanici_olustur, cagri_olustur):
    kullanici_olustur()
    c = cagri_olustur()
    assert eslesen_gonullulere_bildir(c.cagri_id) == 1
    db.session.commit()
    kullanici_olustur()  # sonradan kaydolan uygun kişi yalnızca yeni çalıştırmada eklenir
    assert eslesen_gonullulere_bildir(c.cagri_id) == 1
    assert eslesen_gonullulere_bildir(c.cagri_id) == 0
    db.session.commit()
    assert db.session.scalar(select(func.count()).select_from(Bildirim)) == 2


def test_aktif_olmayan_ilan_icin_eslestirme_yok(app, kullanici_olustur, cagri_olustur):
    kullanici_olustur()
    for durum in ("incelemede", "reddedildi", "iptal", "karsilandi", "suresi_doldu"):
        c = cagri_olustur(durum=durum)
        assert eslesen_gonullulere_bildir(c.cagri_id) == 0
    assert eslesen_gonullulere_bildir(999999) == 0


def test_sahipsiz_ilan_icin_eslestirme_calisir(app, kullanici_olustur, cagri_olustur):
    kullanici_olustur()
    c = cagri_olustur(olusturan_id=None)
    assert eslesen_gonullulere_bildir(c.cagri_id) == 1


def test_suresi_dolan_aktif_ilanlar_kapanir(app, cagri_olustur):
    simdi = utcnow()
    eski = cagri_olustur(olusturma_tarihi=simdi - timedelta(hours=30), son_gecerlilik=simdi - timedelta(hours=1))
    gecerli = cagri_olustur()
    bekleyen = cagri_olustur(durum="incelemede", olusturma_tarihi=simdi - timedelta(hours=30),
                             son_gecerlilik=simdi - timedelta(hours=1))
    assert suresi_dolanlari_kapat() == 2  # aktif + onay beklerken süresi geçen
    db.session.commit()
    db.session.expire_all()
    assert db.session.get(AcilCagri, eski.cagri_id).durum == "suresi_doldu"
    assert db.session.get(AcilCagri, gecerli.cagri_id).durum == "aktif"
    assert db.session.get(AcilCagri, bekleyen.cagri_id).durum == "suresi_doldu"


# ---------- seed, yapılandırma ----------
def test_seed_beklenen_veriyi_kurar_ve_ikinci_kez_calismaz(app):
    r = app.test_cli_runner()
    sonuc = r.invoke(args=["seed"])
    assert sonuc.exit_code == 0, sonuc.output
    roller = dict(db.session.execute(select(Kullanici.rol, func.count()).group_by(Kullanici.rol)).all())
    assert roller == {"yonetici": 1, "gonullu": 3, "talep_sahibi": 1}
    assert db.session.scalar(select(func.count()).select_from(AcilCagri)) == 5
    assert db.session.scalar(select(func.count()).select_from(Bildirim)) == 1
    assert "Sifre" not in sonuc.output
    assert r.invoke(args=["seed"]).exit_code != 0


def test_seed_yayinda_calismaz(app):
    app.config["APP_ENV"] = "production"
    sonuc = app.test_cli_runner().invoke(args=["seed"])
    assert sonuc.exit_code != 0
    assert db.session.scalar(select(func.count()).select_from(Kullanici)) == 0


def test_create_admin_parolayi_hashler(app):
    sonuc = app.test_cli_runner().invoke(
        args=["create-admin", "--eposta", "Yonetici@Ornek.test", "--ad-soyad", "Y Y", "--sehir", "Bartın",
              "--kan-grubu", "0+", "--parola", "uzunparola123"],
    )
    assert sonuc.exit_code == 0, sonuc.output
    y = db.session.scalar(select(Kullanici))
    assert y.rol == "yonetici" and y.eposta == "yonetici@ornek.test"
    assert y.sifre_hash != "uzunparola123" and y.check_password("uzunparola123")


def test_sure_sonu_komutu(app, cagri_olustur):
    simdi = utcnow()
    cagri_olustur(olusturma_tarihi=simdi - timedelta(hours=3), son_gecerlilik=simdi - timedelta(hours=1))
    sonuc = app.test_cli_runner().invoke(args=["sure-sonu"])
    assert sonuc.exit_code == 0 and "1 ilan" in sonuc.output


def test_veritabani_adresi_normalize_edilir():
    assert normalize_db_url("postgres://u:p@h/db") == "postgresql+psycopg2://u:p@h/db"
    assert normalize_db_url("postgresql://u:p@h/db") == "postgresql+psycopg2://u:p@h/db"
    assert normalize_db_url("sqlite:///x.db") == "sqlite:///x.db"


def test_yayinda_gizli_anahtar_ve_veritabani_zorunlu(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app("production")
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@h/db")
    app = create_app("production")
    assert app.config["SQLALCHEMY_DATABASE_URI"].startswith("postgresql+psycopg2://")
    assert app.config["SESSION_COOKIE_SECURE"] is True


def test_iller_listesi():
    assert len(ILLER) == 81 and len(set(ILLER)) == 81


# ---------- migration zinciri (iki veritabanında) ----------
@pytest.fixture
def bos_app(tmp_path):
    import os

    url = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'migrasyon.db'}"
    app = create_app("testing", {"SQLALCHEMY_DATABASE_URI": url})

    def temizle():
        db.session.remove()
        db.drop_all()
        with db.engine.begin() as c:
            c.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
            if c.dialect.name == "postgresql":
                c.exec_driver_sql("DROP FUNCTION IF EXISTS yonetici_log_salt_ekleme()")

    with app.app_context():
        temizle()
        yield app
        temizle()


def test_migrationlar_bos_veritabanindan_kurar_ve_geri_alir(bos_app):
    from flask_migrate import downgrade, upgrade
    from sqlalchemy import inspect, text

    dizin = str(KOK / "migrations")
    upgrade(directory=dizin)
    assert {"kullanicilar", "acil_cagrilar", "bildirimler", "bagis_kayitlari", "yonetici_log"} <= set(
        inspect(db.engine).get_table_names())

    # Sütun varsayılanları (server_default) iki veritabanında da çalışıyor
    db.session.execute(text(
        "INSERT INTO kullanicilar (ad_soyad, eposta, sifre_hash, sehir, kan_grubu, kvkk_onay_tarihi) "
        "VALUES ('A B', 'a@b.test', 'x', 'Bartın', 'A+', :t)"), {"t": utcnow()})
    db.session.commit()
    k = db.session.scalar(select(Kullanici))
    assert (k.rol, k.bildirim_izni, k.aktif_mi) == ("gonullu", False, True) and k.kayit_tarihi is not None

    # Salt-ekleme tetikleyicisi migration'dan geliyor
    y = Kullanici(ad_soyad="Y", eposta="y@b.test", sifre_hash="x", sehir="Bartın", kan_grubu="0+",
                  rol="yonetici", kvkk_onay_tarihi=utcnow())
    db.session.add(y)
    db.session.commit()
    log = log_yaz(y.kullanici_id, "ONAYLA", detay="x")
    db.session.commit()
    hata_bekle(lambda: db.session.execute(
        update(YoneticiLog).where(YoneticiLog.log_id == log.log_id).values(islem_detayi="y")))
    hata_bekle(lambda: db.session.execute(delete(YoneticiLog)))
    hata_bekle(lambda: db.session.execute(  # CHECK kısıtı migration'da da var
        text("INSERT INTO kullanicilar (ad_soyad, eposta, sifre_hash, sehir, kan_grubu, kvkk_onay_tarihi) "
             "VALUES ('Z', 'z@b.test', 'x', 'Bartın', 'Q+', :t)"), {"t": utcnow()}))

    db.session.remove()
    if SQLITE_MI():  # migration şeması = referans SQL şeması
        migrasyondan = _sqlite_sema(db.engine.raw_connection().driver_connection)
        ref = sqlite3.connect(":memory:")
        ref.executescript((KOK / "db" / "kandostum_schema_referans.sql").read_text(encoding="utf-8"))
        assert migrasyondan == _sqlite_sema(ref)

    db.session.remove()
    downgrade(directory=dizin, revision="base")
    assert set(inspect(db.engine).get_table_names()) <= {"alembic_version"}


def test_ek_tablo_giris_denemeleri_var_ve_sema_dogru(app):
    from sqlalchemy import inspect as sa_inspect

    sutunlar = {c["name"]: c for c in sa_inspect(db.engine).get_columns("giris_denemeleri")}
    assert set(sutunlar) == {"deneme_id", "anahtar", "zaman"} and not sutunlar["anahtar"]["nullable"]
    assert any(i["name"] == "idx_giris_anahtar_zaman" for i in sa_inspect(db.engine).get_indexes("giris_denemeleri"))


def test_yuk_verisi_uretilir_ve_yayinda_calismaz(app):
    r = app.test_cli_runner()
    sonuc = r.invoke(args=["yuk-verisi", "--kullanici", "20", "--kayit", "100"])
    assert sonuc.exit_code == 0, sonuc.output
    assert db.session.scalar(select(func.count()).select_from(Kullanici)) == 21
    assert db.session.scalar(select(func.count()).select_from(AcilCagri)) == 35
    assert r.invoke(args=["yuk-verisi"]).exit_code != 0                       # dolu veritabanında reddeder
    app.config["APP_ENV"] = "production"
    assert r.invoke(args=["yuk-verisi", "--zorla"]).exit_code != 0            # yayında hiç çalışmaz
