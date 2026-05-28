from datetime import datetime, timedelta, timezone
from typing import Any
import bcrypt
import jwt
from core.config import config


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(subject: str | Any, extra: dict | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=config.auth.access_token_expire_minutes
    )
    payload = {"sub": str(subject), "exp": expire, **(extra or {})}
    return jwt.encode(payload, config.auth.secret_key, algorithm=config.auth.algorithm)


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token, config.auth.secret_key, algorithms=[config.auth.algorithm]
    )
