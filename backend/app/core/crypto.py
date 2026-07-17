from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta
from typing import Any

from cryptography.fernet import Fernet

from app.core.config import get_settings
from app.core.time import utc_now

PASSWORD_ALGORITHM = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 390_000
SESSION_DAYS = 7


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hash_token(token: str) -> str:
    return _sha256(token)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def session_expiry() -> datetime:
    return utc_now() + timedelta(days=SESSION_DAYS)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PASSWORD_ITERATIONS,
    )
    return (
        f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}${salt}$"
        f"{base64.b64encode(derived).decode('ascii')}"
    )


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected = password_hash.split("$", 3)
        if algorithm != PASSWORD_ALGORITHM:
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iterations),
        )
        candidate = base64.b64encode(derived).decode("ascii")
        return hmac.compare_digest(candidate, expected)
    except (TypeError, ValueError):
        return False


def _fernet() -> Fernet:
    digest = hashlib.sha256(get_settings().app_secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_json(value: Any) -> str:
    plaintext = json.dumps(value).encode("utf-8")
    return _fernet().encrypt(plaintext).decode("utf-8")


def decrypt_json(value: str) -> Any:
    plaintext = _fernet().decrypt(value.encode("utf-8"))
    return json.loads(plaintext.decode("utf-8"))
