"""Zaman yardımcıları. Veritabanı UTC (saat dilimsiz) tutar; kullanıcıya İstanbul saatiyle gösterilir."""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

YEREL_SAAT = ZoneInfo("Europe/Istanbul")
UTC = ZoneInfo("UTC")


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def bugun() -> date:
    """Kullanıcının takvim günü (İstanbul). 'Gelecek tarih' kontrolü ve gün sayacı bunu kullanır."""
    return datetime.now(YEREL_SAAT).date()


def kalan_sure_metni(bitis, simdi=None) -> str:
    simdi = simdi or utcnow()
    saniye = int((bitis - simdi).total_seconds())
    if saniye <= 0:
        return "Süresi doldu"
    saat, kalan = divmod(saniye, 3600)
    dakika = kalan // 60
    if saat:
        return f"{saat} sa {dakika} dk kaldı"
    return f"{max(dakika, 1)} dk kaldı"
