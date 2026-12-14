import hashlib
import hmac
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt


logger = logging.getLogger(__name__)
_configured_secret = os.getenv("CAR_RENTAL_SECRET_KEY")
if not _configured_secret and os.getenv("APP_ENV", "development").lower() == "production":
    raise RuntimeError("CAR_RENTAL_SECRET_KEY must be configured in production")
if not _configured_secret:
    _configured_secret = secrets.token_urlsafe(32)
    logger.warning(
        "CAR_RENTAL_SECRET_KEY is not set; access tokens will be invalidated after restart"
    )

JWT_SECRET_KEY = _configured_secret
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60
PASSWORD_SCRYPT_N = 2**14
PASSWORD_SCRYPT_R = 8
PASSWORD_SCRYPT_P = 1
PASSWORD_SALT_BYTES = 16
PASSWORD_HASH_BYTES = 64


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(PASSWORD_SALT_BYTES)
    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=PASSWORD_SCRYPT_N,
        r=PASSWORD_SCRYPT_R,
        p=PASSWORD_SCRYPT_P,
        dklen=PASSWORD_HASH_BYTES,
    )
    return "scrypt${}${}${}${}${}".format(
        PASSWORD_SCRYPT_N,
        PASSWORD_SCRYPT_R,
        PASSWORD_SCRYPT_P,
        salt.hex(),
        password_hash.hex(),
    )


def is_password_hash(value: str) -> bool:
    return value.startswith("scrypt$")


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, n_value, r_value, p_value, salt_hex, hash_hex = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        n, r, p = int(n_value), int(r_value), int(p_value)
        if (n, r, p) != (PASSWORD_SCRYPT_N, PASSWORD_SCRYPT_R, PASSWORD_SCRYPT_P):
            return False
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)
        if len(salt) != PASSWORD_SALT_BYTES or len(expected_hash) != PASSWORD_HASH_BYTES:
            return False
        actual_hash = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected_hash),
        )
        return hmac.compare_digest(actual_hash, expected_hash)
    except (ValueError, TypeError):
        return False


def create_access_token(client_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(client_id),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def get_token_subject(token: str) -> Optional[int]:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None
