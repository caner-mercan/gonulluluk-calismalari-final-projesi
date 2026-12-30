from functools import wraps
from urllib.parse import urlsplit

from flask import abort, flash, g, redirect, request, session, url_for

from ..extensions import db
from ..models import Kullanici


def yukle_kullanici():
    """Her istekte oturumdaki kullanıcıyı yükler; pasif/silinmiş hesapta veya parola değiştiyse oturumu sonlandırır."""
    g.user = None
    uid = session.get("user_id")
    if uid is None:
        return
    kullanici = db.session.get(Kullanici, uid)
    if kullanici is None or not kullanici.aktif_mi or session.get("parola_izi") != kullanici.parola_izi():
        session.clear()
        return
    g.user = kullanici


def guvenli_hedef(hedef):
    """Açık yönlendirmeyi (open redirect) önler: yalnızca site içi mutlak yola izin verir."""
    if not hedef or not hedef.startswith("/") or hedef.startswith("//") or "\\" in hedef:
        return None
    parca = urlsplit(hedef)
    if parca.scheme or parca.netloc:
        return None
    return hedef


def login_required(gorunum):
    @wraps(gorunum)
    def sarmal(*args, **kwargs):
        if g.get("user") is None:
            flash("Bu sayfayı görmek için giriş yapmalısın.", "warning")
            hedef = request.full_path.rstrip("?") if request.method == "GET" else None
            return redirect(url_for("auth.giris", next=hedef))
        return gorunum(*args, **kwargs)

    return sarmal


def role_required(*roller):
    def dekorator(gorunum):
        @wraps(gorunum)
        @login_required
        def sarmal(*args, **kwargs):
            if g.user.rol not in roller:
                abort(403)
            return gorunum(*args, **kwargs)

        return sarmal

    return dekorator
