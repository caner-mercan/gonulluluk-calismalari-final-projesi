from flask import Blueprint

bp = Blueprint("ilan", __name__)

from . import routes  # noqa: E402,F401
