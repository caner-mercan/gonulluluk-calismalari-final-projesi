"""İsteğe bağlı e-posta bildirimi (Could). Varsayılan KAPALI: EPOSTA_BILDIRIM=1 ile açılır.

İletişim telefonu e-postaya KONMAZ; yalnızca ilanın özeti ve giriş yapılacak bağlantı gider.
Gönderim hatası onay işlemini asla bozmaz.

BREVO_API_KEY varsa gönderim HTTPS üzerinden yapılır (Render ücretsiz planı SMTP portlarını engeller), yoksa SMTP kullanılır.
"""
import json
import smtplib
import urllib.request
from email.message import EmailMessage

from flask import current_app
from sqlalchemy import select

from .extensions import db
from .models import Kullanici


BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def gonderim_hazir(cfg) -> bool:
    return bool(cfg.get("EPOSTA_GONDEREN") and (cfg.get("BREVO_API_KEY") or cfg.get("SMTP_HOST")))


def _brevo(cfg, kime, konu, metin):
    istek = urllib.request.Request(
        cfg.get("BREVO_URL") or BREVO_URL, method="POST",
        headers={"api-key": cfg["BREVO_API_KEY"], "Content-Type": "application/json", "Accept": "application/json"},
        data=json.dumps({
            "sender": {"name": "KanDostum", "email": cfg["EPOSTA_GONDEREN"]},
            "to": [{"email": kime}], "subject": konu, "textContent": metin,
        }).encode("utf-8"),
    )
    with urllib.request.urlopen(istek, timeout=10):  # 4xx/5xx yanıtlar HTTPError fırlatır
        pass


def _smtp_ac(cfg):
    sunucu = smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=10)
    if cfg.get("SMTP_TLS"):
        sunucu.starttls()
    if cfg.get("SMTP_KULLANICI"):
        sunucu.login(cfg["SMTP_KULLANICI"], cfg["SMTP_PAROLA"])
    return sunucu


def _smtp_ile(sunucu, cfg, kime, konu, metin):
    ileti = EmailMessage()
    ileti["Subject"], ileti["From"], ileti["To"] = konu, cfg["EPOSTA_GONDEREN"], kime
    ileti.set_content(metin)
    sunucu.send_message(ileti)


def gonder(kime, konu, metin):
    """Tek e-posta gönderir; başarısızlıkta hata fırlatır."""
    cfg = current_app.config
    if cfg.get("BREVO_API_KEY"):
        _brevo(cfg, kime, konu, metin)
        return
    with _smtp_ac(cfg) as sunucu:
        _smtp_ile(sunucu, cfg, kime, konu, metin)


def bildirim_eposta_gonder(cagri, kullanici_idleri) -> int:
    cfg = current_app.config
    if not cfg.get("EPOSTA_BILDIRIM") or not kullanici_idleri:
        return 0
    alicilar = db.session.execute(
        select(Kullanici.eposta).where(Kullanici.kullanici_id.in_(kullanici_idleri))
    ).scalars().all()
    taban = (cfg.get("UYGULAMA_URL") or "").rstrip("/")
    konu = f"KanDostum: {cagri.sehir}, {cagri.kan_grubu} kan grubuna acil ihtiyaç"
    metin = (
        f"Şehrinde ({cagri.sehir}) {cagri.kan_grubu} kan grubuna acil ihtiyaç ilanı var.\n"
        f"Kurum: {cagri.kurum_adi}\n\n"
        f"Ayrıntı ve iletişim için giriş yap: {taban}/ilan/{cagri.cagri_id}\n\n"
        "KanDostum bir duyuru aracıdır; bağışa uygunluğu sağlık kuruluşu belirler.\n"
        "Bildirimleri profilinden kapatabilirsin."
    )
    gonderilen = 0
    try:
        if cfg.get("BREVO_API_KEY"):
            for adres in alicilar:
                _brevo(cfg, adres, konu, metin)
                gonderilen += 1
        else:
            with _smtp_ac(cfg) as sunucu:
                for adres in alicilar:
                    _smtp_ile(sunucu, cfg, adres, konu, metin)
                    gonderilen += 1
    except Exception:  # noqa: BLE001
        current_app.logger.exception("E-posta bildirimi gönderilemedi")
    return gonderilen
