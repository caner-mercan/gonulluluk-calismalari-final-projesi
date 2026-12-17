"""İsteğe bağlı e-posta bildirimi (Could). Varsayılan KAPALI: EPOSTA_BILDIRIM=1 ile açılır.

İletişim telefonu e-postaya KONMAZ; yalnızca ilanın özeti ve giriş yapılacak bağlantı gider.
Gönderim hatası onay işlemini asla bozmaz.
"""
import smtplib
from email.message import EmailMessage

from flask import current_app
from sqlalchemy import select

from .extensions import db
from .models import Kullanici


def bildirim_eposta_gonder(cagri, kullanici_idleri) -> int:
    cfg = current_app.config
    if not cfg.get("EPOSTA_BILDIRIM") or not kullanici_idleri:
        return 0
    alicilar = db.session.execute(
        select(Kullanici.eposta).where(Kullanici.kullanici_id.in_(kullanici_idleri))
    ).scalars().all()
    taban = (cfg.get("UYGULAMA_URL") or "").rstrip("/")
    gonderilen = 0
    try:
        with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=10) as sunucu:
            if cfg.get("SMTP_TLS"):
                sunucu.starttls()
            if cfg.get("SMTP_KULLANICI"):
                sunucu.login(cfg["SMTP_KULLANICI"], cfg["SMTP_PAROLA"])
            for adres in alicilar:
                ileti = EmailMessage()
                ileti["Subject"] = f"KanDostum: {cagri.sehir}, {cagri.kan_grubu} kan grubuna acil ihtiyaç"
                ileti["From"] = cfg["EPOSTA_GONDEREN"]
                ileti["To"] = adres
                ileti.set_content(
                    f"Şehrinde ({cagri.sehir}) {cagri.kan_grubu} kan grubuna acil ihtiyaç ilanı var.\n"
                    f"Kurum: {cagri.kurum_adi}\n\n"
                    f"Ayrıntı ve iletişim için giriş yap: {taban}/ilan/{cagri.cagri_id}\n\n"
                    "KanDostum bir duyuru aracıdır; bağışa uygunluğu sağlık kuruluşu belirler.\n"
                    "Bildirimleri profilinden kapatabilirsin."
                )
                sunucu.send_message(ileti)
                gonderilen += 1
    except Exception:  # noqa: BLE001
        current_app.logger.exception("E-posta bildirimi gönderilemedi")
    return gonderilen
