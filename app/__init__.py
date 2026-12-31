import os

from dotenv import load_dotenv
from flask import Flask, g, render_template, session
from flask_wtf.csrf import CSRFError
from sqlalchemy import event
from sqlalchemy.engine import Engine

from .config import BASE_DIR, build_config, normalize_db_url, validate_production
from .extensions import csrf, db, migrate

from .zaman import UTC, YEREL_SAAT  # noqa: E402


@event.listens_for(Engine, "connect")
def _sqlite_yabanci_anahtar(dbapi_con, _kayit):
    """SQLite'ta FK kısıtları varsayılan olarak kapalıdır; her bağlantıda açılır."""
    import sqlite3

    if isinstance(dbapi_con, sqlite3.Connection):
        cur = dbapi_con.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


def create_app(env_name=None, overrides=None):
    load_dotenv(BASE_DIR / ".env")
    app = Flask(__name__, instance_path=str(BASE_DIR / "instance"))
    cfg = build_config(env_name)
    if overrides:
        cfg.update(overrides)
    cfg["SQLALCHEMY_DATABASE_URI"] = normalize_db_url(cfg["SQLALCHEMY_DATABASE_URI"])
    app.config.from_mapping(cfg)
    if app.config["APP_ENV"] == "production":
        validate_production(app.config)
    os.makedirs(app.instance_path, exist_ok=True)
    if app.config["GUVENILIR_PROXY_SAYISI"] > 0:  # ters vekil (Render, nginx…) arkasında gerçek istemci IP'si
        from werkzeug.middleware.proxy_fix import ProxyFix

        n = app.config["GUVENILIR_PROXY_SAYISI"]
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=n, x_proto=n, x_host=n)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    from . import models  # noqa: F401  (tabloları metadata'ya kaydeder)
    from .admin import bp as admin_bp
    from .auth import bp as auth_bp
    from .auth.utils import yukle_kullanici
    from .bagis import bp as bagis_bp
    from .bildirim import bp as bildirim_bp
    from .hesap import bp as hesap_bp
    from .ilan import bp as ilan_bp
    from .main import bp as main_bp
    from .profil import bp as profil_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profil_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(ilan_bp)
    app.register_blueprint(bildirim_bp)
    app.register_blueprint(bagis_bp)
    app.register_blueprint(hesap_bp)
    app.before_request(yukle_kullanici)

    @app.context_processor
    def _sablon_degiskenleri():
        from .bildirim.servis import okunmamis_say
        from .ilan.servis import bekleyen_say
        kullanici = g.get("user")
        okunmamis = bekleyen = 0
        if kullanici is not None:
            try:
                okunmamis = okunmamis_say(kullanici.kullanici_id)
                if kullanici.yonetici_mi:
                    bekleyen = bekleyen_say()
            except Exception:  # noqa: BLE001  (hata sayfası bile çizilebilsin)
                db.session.rollback()
        return {"current_user": kullanici, "okunmamis_sayisi": okunmamis, "bekleyen_sayisi": bekleyen}

    from .sabitler import DURUM_ACIKLAMALARI, DURUM_ETIKETLERI, ILAN_ACABILEN_ROLLER

    app.jinja_env.globals["durum_aciklamalari"] = DURUM_ACIKLAMALARI
    app.jinja_env.globals["durum_etiketleri"] = DURUM_ETIKETLERI  # içe aktarılan makrolar da görebilsin

    app.jinja_env.globals["ilan_acabilen_roller"] = ILAN_ACABILEN_ROLLER

    @app.template_filter("kalan")
    def _kalan(bitis):
        from .zaman import kalan_sure_metni

        return kalan_sure_metni(bitis)

    @app.template_filter("yerel")
    def _yerel(dt, bicim="%d.%m.%Y %H:%M"):
        if dt is None:
            return "—"
        return dt.replace(tzinfo=UTC).astimezone(YEREL_SAAT).strftime(bicim)

    @app.template_filter("tarih")
    def _tarih(d):
        return "—" if d is None else d.strftime("%d.%m.%Y")

    @app.after_request
    def _guvenlik_basliklari(yanit):
        yanit.headers.setdefault("X-Content-Type-Options", "nosniff")
        yanit.headers.setdefault("X-Frame-Options", "DENY")
        yanit.headers.setdefault("Referrer-Policy", "same-origin")
        yanit.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'",
        )
        yanit.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
        if app.config["SESSION_COOKIE_SECURE"]:  # HTTPS üzerinde yayın: tarayıcıya yalnızca HTTPS kullanmasını söyler
            yanit.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return yanit

    def _hata(kod, baslik, mesaj):
        return render_template("errors/hata.html", kod=kod, baslik=baslik, mesaj=mesaj), kod

    @app.errorhandler(400)
    def _400(e):
        return _hata(400, "Geçersiz istek", "İsteğin okunamadı. Sayfayı yenileyip tekrar dene.")

    @app.errorhandler(CSRFError)
    def _csrf(e):
        return _hata(
            400,
            "Oturum doğrulaması başarısız",
            "Form süresi dolmuş ya da doğrulama belirteci eksik. Sayfayı yenileyip tekrar dene.",
        )

    @app.errorhandler(403)
    def _403(e):
        return _hata(403, "Bu sayfaya erişim yetkin yok", "Bu sayfa farklı bir rol için ayrılmış.")

    @app.errorhandler(404)
    def _404(e):
        return _hata(404, "Sayfa bulunamadı", "Aradığın adres yok ya da taşınmış olabilir.")

    @app.errorhandler(413)
    def _413(e):
        return _hata(413, "İstek çok büyük", "Gönderilen veri izin verilen boyutu aşıyor.")

    @app.errorhandler(500)
    def _500(e):
        db.session.rollback()
        return _hata(500, "Beklenmeyen bir hata oluştu", "Sorun kaydedildi. Biraz sonra tekrar dene.")

    from .cli import register_cli

    register_cli(app)
    return app
