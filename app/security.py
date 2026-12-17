from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(parola: str) -> str:
    iterasyon = current_app.config.get("PASSWORD_HASH_ITERATIONS", 600_000)
    return generate_password_hash(parola, method=f"pbkdf2:sha256:{iterasyon}")


def verify_password(hash_degeri: str, parola: str) -> bool:
    return check_password_hash(hash_degeri, parola)
