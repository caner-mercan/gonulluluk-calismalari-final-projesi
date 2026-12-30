"""Parola sıfırlama bağlantısı: imzalı, süreli ve tek kullanımlık (veritabanında ek tablo gerekmez).

Belirteç, parola özetinin bir izini taşır; parola değişince iz de değişir ve eski bağlantılar geçersiz kalır.
"""
import threading

from flask import current_app
from itsdangerous import BadData, URLSafeTimedSerializer

from ..eposta import gonder, gonderim_hazir
from ..extensions import db
from ..models import Kullanici


def _imzalayici():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="parola-sifirlama")


def acik_mi():
    """E-posta servisi ve site adresi ayarlı değilse özellik kapalıdır."""
    return bool(current_app.config["UYGULAMA_URL"]) and gonderim_hazir(current_app.config)


def belirtec_uret(kullanici):
    return _imzalayici().dumps([kullanici.kullanici_id, kullanici.parola_izi()])


def belirtec_coz(belirtec):
    """Geçerliyse kullanıcıyı, değilse None döndürür."""
    try:
        uid, iz = _imzalayici().loads(belirtec, max_age=current_app.config["SIFIRLAMA_DAKIKA"] * 60)
    except (BadData, ValueError, TypeError):
        return None
    kullanici = db.session.get(Kullanici, uid)
    if kullanici is None or not kullanici.aktif_mi or iz != kullanici.parola_izi():
        return None
    return kullanici


def baglanti_gonder(kullanici):
    # Adres istekten (Host başlığı) değil ayardan alınır; yoksa saldırgan bağlantıyı kendi sitesine yönlendirebilir.
    cfg = current_app.config
    baglanti = f"{cfg['UYGULAMA_URL'].rstrip('/')}/parola-sifirla/{belirtec_uret(kullanici)}"
    metin = (
        "KanDostum hesabın için parola yenileme istendi.\n\n"
        f"Yeni parola belirlemek için: {baglanti}\n\n"
        f"Bağlantı {cfg['SIFIRLAMA_DAKIKA']} dakika geçerlidir ve bir kez kullanılabilir.\n"
        "Bu isteği sen yapmadıysan bu e-postayı yok say; parolan değişmez."
    )
    uygulama, adres = current_app._get_current_object(), kullanici.eposta

    def isle():
        with uygulama.app_context():
            try:
                gonder(adres, "KanDostum: parola yenileme", metin)
            except Exception as hata:  # noqa: BLE001  (adres ve bağlantı günlüğe yazılmaz)
                uygulama.logger.error("Parola yenileme e-postası gönderilemedi: %s", type(hata).__name__)

    if uygulama.testing:
        isle()
    else:  # arka planda: yanıt süresi hesabın var olup olmadığını belli etmesin
        threading.Thread(target=isle, daemon=True).start()
