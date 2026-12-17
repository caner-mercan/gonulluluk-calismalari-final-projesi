from flask import Blueprint

bp = Blueprint("profil", __name__)

from . import routes  # noqa: E402,F401
