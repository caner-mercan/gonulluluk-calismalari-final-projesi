"""Sayfa yanıt süreleri ölçümü (Flask test istemcisi; ağ gecikmesi hariç, uygulama + veritabanı süresi).

Kullanım:
  DATABASE_URL=sqlite:///perf.db flask db upgrade && flask yuk-verisi && python scripts/performans.py
Hedef (Faz 6): sayfa başına ortalama < 3 sn.
"""
import os
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app  # noqa: E402
from app.models import AcilCagri, Kullanici

TEKRAR = int(sys.argv[1]) if len(sys.argv) > 1 else 20
PAROLA = "Deneme1234"


def giris(app, eposta):
    c = app.test_client()
    html = c.get("/giris").get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    r = c.post("/giris", data={"eposta": eposta, "sifre": PAROLA, "csrf_token": token})
    assert r.status_code == 302, f"{eposta} giriş yapamadı ({r.status_code})"
    return c


def main():
    app = create_app(os.environ.get("APP_ENV", "development"))
    app.config["WTF_CSRF_ENABLED"] = True
    with app.app_context():
        from app.extensions import db
        gonullu = db.session.query(Kullanici).filter_by(rol="gonullu", sehir="Bartın").first()
        sahip = db.session.query(Kullanici).filter_by(rol="talep_sahibi").first()
        yonetici = db.session.query(Kullanici).filter_by(rol="yonetici").first()
        from app.zaman import utcnow
        ilan_id = db.session.query(AcilCagri.cagri_id).filter(
            AcilCagri.durum == "aktif", AcilCagri.son_gecerlilik > utcnow()).first()[0]
        say = {t: db.session.query(m).count() for t, m in (("kullanici", Kullanici), ("ilan", AcilCagri))}
        eposta = {"g": gonullu.eposta, "s": sahip.eposta, "y": yonetici.eposta}
        print(f"Veritabanı: {db.engine.url.render_as_string(hide_password=True)}  |  {say}")
    istemci = {k: giris(app, e) for k, e in eposta.items()}
    sayfalar = [
        ("anasayfa (anonim)", None, "/"), ("aktif çağrılar", "g", "/ilanlar"), ("aktif çağrılar s.3", "g", "/ilanlar?sayfa=3"),
        ("çağrılar filtreli", "g", "/ilanlar?sehir=Bartın&kan_grubu=A%2B"), ("ilan detay", "g", f"/ilan/{ilan_id}"),
        ("bildirimler", "g", "/bildirimler"), ("bağışlarım", "g", "/bagis"), ("panelim", "g", "/panel"),
        ("ilanlarım", "s", "/ilanlarim"), ("yönetici paneli", "y", "/yonetici"),
        ("onay kuyruğu", "y", "/yonetici/ilanlar"), ("işlem günlüğü", "y", "/yonetici/gunluk"),
    ]
    anon = app.test_client()
    print(f"{'sayfa':<24}{'ort ms':>9}{'p95 ms':>9}{'en çok':>9}  durum")
    en_kotu = 0
    for ad, rol, url in sayfalar:
        c = anon if rol is None else istemci[rol]
        sureler, kodlar = [], set()
        for _ in range(TEKRAR):
            t = time.perf_counter()
            r = c.get(url)
            sureler.append((time.perf_counter() - t) * 1000)
            kodlar.add(r.status_code)
        sureler.sort()
        ort = statistics.mean(sureler)
        en_kotu = max(en_kotu, ort)
        print(f"{ad:<24}{ort:>9.1f}{sureler[int(len(sureler) * .95) - 1]:>9.1f}{sureler[-1]:>9.1f}  {sorted(kodlar)}")
    print(f"\nEn yavaş sayfanın ortalaması: {en_kotu:.1f} ms  → {'HEDEF TUTTU (<3000 ms)' if en_kotu < 3000 else 'HEDEF AŞILDI'}")
    sys.exit(0 if en_kotu < 3000 else 1)


if __name__ == "__main__":
    main()
