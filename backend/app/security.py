import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt

from .config import get_settings

settings = get_settings()
ALGORITHM = "HS256"
COOKIE_NAME = "sp_session"
REFRESH_COOKIE_NAME = "sp_refresh"
# The refresh cookie is only ever sent to this endpoint (the API is mounted under /api)
REFRESH_COOKIE_PATH = "/api/auth/refresh"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: Optional[str]) -> bool:
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode("utf-8"))
    except ValueError:
        return False


def _create_token(user_id: int, typ: str, lifetime: timedelta) -> str:
    exp = datetime.now(timezone.utc) + lifetime
    return jwt.encode({"sub": str(user_id), "typ": typ, "exp": exp}, settings.secret_key, algorithm=ALGORITHM)


def _decode_token(token: str, typ: str) -> Optional[int]:
    """The token type is enforced so a refresh token can never be used as an access token or vice versa."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        if payload.get("typ") != typ:
            return None
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


def create_access_token(user_id: int) -> str:
    return _create_token(user_id, "access", timedelta(minutes=settings.access_token_minutes))


def decode_access_token(token: str) -> Optional[int]:
    return _decode_token(token, "access")


def create_refresh_token(user_id: int) -> str:
    return _create_token(user_id, "refresh", timedelta(days=settings.refresh_token_days))


def decode_refresh_token(token: str) -> Optional[int]:
    return _decode_token(token, "refresh")


def new_reset_token() -> tuple:
    """Returns (raw_token, sha256_hash). Only the hash is stored."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_reset_token(raw)


def hash_reset_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
