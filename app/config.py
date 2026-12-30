"""Yapılandırma: tüm gizli ve ortama bağlı değerler ortam değişkenlerinden okunur."""
import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEV_SECRET = "gelistirme-icin-gizli-anahtar-uretimde-kullanma"


def normalize_db_url(url: str) -> str:
    """Barındırıcıların verdiği 'postgres://' / 'postgresql://' adreslerini sürücülü biçime çevirir."""
    for eski in ("postgres://", "postgresql://"):
        if url.startswith(eski):
            return "postgresql+psycopg2://" + url[len(eski):]
    return url


def _bool(deger, varsayilan):
    if deger is None or deger == "":
        return varsayilan
    return str(deger).strip().lower() in ("1", "true", "evet", "yes", "on")


def build_config(env_name=None):
    env_name = (env_name or os.environ.get("APP_ENV") or "development").lower()
    if env_name not in ("development", "production", "testing"):
        raise RuntimeError(f"APP_ENV geçersiz: {env_name!r} (development | production | testing)")
    uretim = env_name == "production"

    db_url = os.environ.get("DATABASE_URL", "").strip()
    if db_url:
        db_url = normalize_db_url(db_url)
    else:
        db_url = "sqlite:///" + str(BASE_DIR / "instance" / "kandostum.db")

    cfg = {
        "APP_ENV": env_name,
        "SECRET_KEY": os.environ.get("SECRET_KEY") or DEV_SECRET,
        "SQLALCHEMY_DATABASE_URI": db_url,
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        # Oturum: tarayıcı betikleri çerezi okuyamaz, çapraz site isteklerde gönderilmez.
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": _bool(os.environ.get("SESSION_COOKIE_SECURE"), uretim),
        "PERMANENT_SESSION_LIFETIME": timedelta(minutes=30),  # hareketsizlik zaman aşımı
        "WTF_CSRF_TIME_LIMIT": 3600,
        "PASSWORD_HASH_ITERATIONS": 600_000,
        "GIRIS_EPOSTA_SINIRI": int(os.environ.get("GIRIS_EPOSTA_SINIRI", "5")),
        "GIRIS_IP_SINIRI": int(os.environ.get("GIRIS_IP_SINIRI", "30")),
        "GUVENILIR_PROXY_SAYISI": int(os.environ.get("GUVENILIR_PROXY_SAYISI", "0")),
        "GIRIS_PENCERE_DK": int(os.environ.get("GIRIS_PENCERE_DK", "15")),
        "MAX_CONTENT_LENGTH": 64 * 1024,  # formlar küçüktür
        # İsteğe bağlı e-posta bildirimi: varsayılan KAPALI
        "EPOSTA_BILDIRIM": _bool(os.environ.get("EPOSTA_BILDIRIM"), False),
        "BREVO_API_KEY": os.environ.get("BREVO_API_KEY", "").strip(),
        "SMTP_HOST": os.environ.get("SMTP_HOST", ""),
        "SMTP_PORT": int(os.environ.get("SMTP_PORT", "587")),
        "SMTP_KULLANICI": os.environ.get("SMTP_KULLANICI", ""),
        "SMTP_PAROLA": os.environ.get("SMTP_PAROLA", ""),
        "SMTP_TLS": _bool(os.environ.get("SMTP_TLS"), True),
        "EPOSTA_GONDEREN": os.environ.get("EPOSTA_GONDEREN", "kandostum@localhost").strip(),
        "UYGULAMA_URL": os.environ.get("UYGULAMA_URL", "").strip(),
        "SIFIRLAMA_DAKIKA": 30,  # parola yenileme bağlantısının ömrü
    }
    if env_name == "testing":
        cfg["TESTING"] = True
        cfg["PASSWORD_HASH_ITERATIONS"] = 1_000  # testleri hızlandırır; yalnızca test ortamında
        cfg["SQLALCHEMY_DATABASE_URI"] = os.environ.get("TEST_DATABASE_URL") or "sqlite://"
        if cfg["SQLALCHEMY_DATABASE_URI"] != "sqlite://":
            cfg["SQLALCHEMY_DATABASE_URI"] = normalize_db_url(cfg["SQLALCHEMY_DATABASE_URI"])
    return cfg


def validate_production(cfg):
    sorunlar = []
    if cfg["SECRET_KEY"] == DEV_SECRET or len(cfg["SECRET_KEY"]) < 32:
        sorunlar.append("SECRET_KEY tanımlı değil veya 32 karakterden kısa")
    if not os.environ.get("DATABASE_URL"):
        sorunlar.append("DATABASE_URL tanımlı değil (yayında SQLite dosyası kullanılmaz)")
    if sorunlar:
        raise RuntimeError("Yayın yapılandırması eksik: " + "; ".join(sorunlar))
