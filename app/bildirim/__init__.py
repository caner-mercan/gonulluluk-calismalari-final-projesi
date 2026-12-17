from flask import Blueprint

bp = Blueprint("bildirim", __name__)

from . import routes  # noqa: E402,F401
