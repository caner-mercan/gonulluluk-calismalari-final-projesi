from sqlalchemy import func, select

from ..extensions import db
from ..models import AcilCagri, Bildirim
from ..zaman import utcnow


def okunmamis_say(kullanici_id) -> int:
    """Rozet: yalnızca hâlâ yayında olan ilanlara ait okunmamış bildirimler sayılır."""
    return db.session.scalar(
        select(func.count()).select_from(Bildirim).join(AcilCagri, AcilCagri.cagri_id == Bildirim.cagri_id).where(
            Bildirim.kullanici_id == kullanici_id,
            Bildirim.okundu.is_(False),
            AcilCagri.durum == "aktif",
            AcilCagri.son_gecerlilik > utcnow(),
        )
    ) or 0
