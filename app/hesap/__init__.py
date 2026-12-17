from flask import Blueprint

bp = Blueprint("hesap", __name__)

from . import routes  # noqa: E402,F401
