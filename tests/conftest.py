import os
import re
from datetime import timedelta

import pytest
from flask import g
from flask.testing import FlaskClient

from app import create_app
from app.extensions import db
from app.models import AcilCagri, Kullanici, utcnow

PAROLA = "Deneme1234"


class _Istemci(FlaskClient):
    """Testlerde dış uygulama bağlamı açık kalır ve istekler onu paylaşır; gerçekte her istek kendi
    bağlamını (ve boş `g` nesnesini) alır. Bu istemci her istekten önce `g`'yi sıfırlayarak bunu taklit eder."""

    def open(self, *args, **kwargs):
        g.__dict__.clear()
        return super().open(*args, **kwargs)


@pytest.fixture
def app(tmp_path):
    """Her test temiz bir veritabanı alır. TEST_DATABASE_URL verilirse PostgreSQL'e karşı koşar."""
    url = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{tmp_path / 'test.db'}"
    app = create_app("testing", {"SQLALCHEMY_DATABASE_URI": url})
    app.test_client_class = _Istemci
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()  # PostgreSQL'de bağlantı sızıntısını önler


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def kullanici_olustur(app):
    sayac = {"n": 0}

    def _olustur(**kw):
        sayac["n"] += 1
        alanlar = dict(
            ad_soyad=f"Kişi {sayac['n']}", eposta=f"kisi{sayac['n']}@ornek.test",
            sehir="Bartın", kan_grubu="A+", rol="gonullu", bildirim_izni=True,
            kvkk_onay_tarihi=utcnow(),
        )
        if kw.get("rol") == "yonetici":
            alanlar["bildirim_izni"] = False  # create-admin ile aynı varsayılan
        alanlar.update(kw)
        k = Kullanici(**alanlar)
        k.set_password(PAROLA)
        db.session.add(k)
        db.session.commit()
        return k

    return _olustur


@pytest.fixture
def cagri_olustur(app):
    def _olustur(**kw):
        simdi = utcnow()
        alanlar = dict(
            sehir="Bartın", kan_grubu="A+", kurum_adi="Bartın Devlet Hastanesi",
            iletisim="0378 000 00 00", durum="aktif",
            olusturma_tarihi=simdi, son_gecerlilik=simdi + timedelta(hours=24),
        )
        alanlar.update(kw)
        c = AcilCagri(**alanlar)
        db.session.add(c)
        db.session.commit()
        return c

    return _olustur


def csrf_al(client, url="/giris"):
    html = client.get(url).get_data(as_text=True)
    m = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html) or re.search(
        r'value="([^"]+)"[^>]*name="csrf_token"', html
    )
    assert m, f"{url} sayfasında CSRF belirteci yok"
    return m.group(1)


def form_gonder(client, url, veri, form_sayfasi=None, **kw):
    """Önce formu açıp CSRF belirtecini alır, sonra POST eder (gerçek tarayıcı akışı)."""
    veri = dict(veri)
    veri["csrf_token"] = csrf_al(client, form_sayfasi or url)
    m = re.fullmatch(r"/yonetici/ilan/(\d+)/(?:onayla|reddet)", url)
    if m and "iz" not in veri:  # onay kuyruğundaki gizli alan: yöneticinin gördüğü güncel içerik
        cagri = db.session.get(AcilCagri, int(m.group(1)), populate_existing=True)
        veri["iz"] = cagri.icerik_izi() if cagri else ""
    return client.post(url, data=veri, **kw)


def giris_yap(client, eposta, parola=PAROLA):
    return form_gonder(client, "/giris", {"eposta": eposta, "sifre": parola})


def oturum(app, kullanici):
    """Verilen kullanıcı olarak giriş yapmış yeni bir istemci."""
    istemci = app.test_client()
    giris_yap(istemci, kullanici.eposta)
    return istemci


ILAN_VERISI = dict(
    kurum_adi="Bartın Devlet Hastanesi", sehir="Bartın", kan_grubu="A+", iletisim="0378 000 00 00",
    aciklama="2 ünite gerekiyor", gecerlilik_saat="24", onay="y",
)


def ilan_gonder(istemci, **degisiklik):
    veri = {**ILAN_VERISI, **degisiklik}
    veri = {k: v for k, v in veri.items() if v is not None}
    return form_gonder(istemci, "/ilan/yeni", veri)
