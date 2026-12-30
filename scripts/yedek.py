"""PostgreSQL yedeği alır ve geri yükler (pg_dump / pg_restore kurulu olmalı).

    python scripts/yedek.py al                       → yedekler/kandostum-YYYYAAGG-SSDDSS.dump
    python scripts/yedek.py yukle yedekler/….dump     → HEDEF_DATABASE_URL adresindeki BOŞ veritabanına yükler

Yedek kaynağı DATABASE_URL, yükleme hedefi ayrı bir değişken olan HEDEF_DATABASE_URL'dir; böylece canlı
veritabanının üzerine yanlışlıkla yazılamaz. Yedek dosyası kişisel veri içerir: paylaşma, GitHub'a gönderme.
"""
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

KLASOR = Path(__file__).resolve().parent.parent / "yedekler"


def adres(degisken):
    url = os.environ.get(degisken, "").strip().replace("postgresql+psycopg2://", "postgresql://", 1)
    if not url.startswith(("postgres://", "postgresql://")):
        sys.exit(f"{degisken} bir PostgreSQL adresi olmalı.")
    return url


def calistir(*komut):
    if not shutil.which(komut[0]):
        sys.exit(f"{komut[0]} bulunamadı. PostgreSQL istemci araçlarını kur.")
    sonuc = subprocess.run(komut, capture_output=True, text=True)
    if sonuc.returncode:
        sys.exit(f"{komut[0]} başarısız:\n{sonuc.stderr.strip()}")
    return sonuc.stdout.strip()


def al():
    url = adres("DATABASE_URL")
    KLASOR.mkdir(exist_ok=True)
    dosya = KLASOR / f"kandostum-{datetime.now():%Y%m%d-%H%M%S}.dump"
    calistir("pg_dump", "--format=custom", "--no-owner", "--no-privileges", f"--file={dosya}", f"--dbname={url}")
    print(f"Yedek alındı: {dosya} ({dosya.stat().st_size} bayt)")


def yukle(dosya):
    url = adres("HEDEF_DATABASE_URL")
    if not Path(dosya).is_file():
        sys.exit(f"Dosya yok: {dosya}")
    sayi = calistir("psql", url, "-Atc", "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
    if sayi != "0":
        sys.exit("Hedef veritabanı boş değil; hiçbir şey yüklenmedi.")
    calistir("pg_restore", "--no-owner", "--no-privileges", "--exit-on-error", "--single-transaction",
             f"--dbname={url}", dosya)
    print("Geri yükleme tamam. Kullanıcı sayısı:", calistir("psql", url, "-Atc", "SELECT count(*) FROM kullanicilar"))


if __name__ == "__main__":
    if sys.argv[1:] == ["al"]:
        al()
    elif len(sys.argv) == 3 and sys.argv[1] == "yukle":
        yukle(sys.argv[2])
    else:
        sys.exit(__doc__)
