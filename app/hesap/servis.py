from sqlalchemy import delete, update

from ..extensions import db
from ..ilan.servis import ACIK
from ..models import AcilCagri, Kullanici

SILINDI = "[silindi]"


def hesabi_sil(kullanici):
    """UC-11 / F-10 (unutulma hakkı). Geri alınamaz.

    - Kullanıcı satırı, bildirimleri ve bağış kayıtları silinir (FK CASCADE).
    - Açtığı ilanlar anonim kalır: sahip bağlantısı kalkar (FK SET NULL), iletişim ve açıklama temizlenir,
      yayındaki veya incelemedeki ilanlar iptal edilir (sahibi olmayan ilan kapatılamaz).
    """
    uid = kullanici.kullanici_id
    try:
        db.session.execute(
            update(AcilCagri).where(AcilCagri.olusturan_id == uid, AcilCagri.durum.in_(ACIK)).values(durum="iptal")
        )
        db.session.execute(
            update(AcilCagri).where(AcilCagri.olusturan_id == uid).values(iletisim=SILINDI, aciklama=None)
        )
        db.session.execute(delete(Kullanici).where(Kullanici.kullanici_id == uid))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    db.session.expunge_all()
