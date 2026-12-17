from flask import Blueprint

bp = Blueprint("bagis", __name__)

from . import routes  # noqa: E402,F401
