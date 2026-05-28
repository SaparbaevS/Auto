import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import config
from core.security import create_access_token, hash_password, verify_password
from models.rbac import Role, UserRole
from models.refresh_token import RefreshToken
from models.user import User
from schemas.auth import LoginRequest
from schemas.user import UserRegister


async def register_user(data: UserRegister, db: AsyncSession) -> User:
    if data.password != data.password_confirm:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    existing = await db.scalar(select(User).where(User.email == data.email))
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        first_name=data.first_name,
        last_name=data.last_name,
        patronymic=data.patronymic,
        email=data.email,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    await db.flush()

    default_role = await db.scalar(select(Role).where(Role.name == "user"))
    if default_role:
        db.add(UserRole(user_id=user.id, role_id=default_role.id))

    await db.commit()
    await db.refresh(user)
    return user


async def login_user(data: LoginRequest, db: AsyncSession) -> tuple[str, str]:
    user = await db.scalar(select(User).where(User.email == data.email))
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=401, detail="Account is deactivated")

    role_names = [ur.role.name for ur in user.user_roles]
    access_token = create_access_token(str(user.id), {"roles": role_names})

    raw_token = secrets.token_urlsafe(64)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(
        days=config.auth.refresh_token_expire_days
    )

    db.add(RefreshToken(user_id=user.id, token_hash=token_hash, expires_at=expires_at))
    await db.commit()

    return access_token, raw_token


async def logout_user(raw_refresh_token: str, db: AsyncSession) -> None:
    token_hash = hashlib.sha256(raw_refresh_token.encode()).hexdigest()
    token = await db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    if token and token.is_valid:
        token.revoked_at = datetime.now(timezone.utc)
        await db.commit()


async def refresh_tokens(raw_refresh_token: str, db: AsyncSession) -> tuple[str, str]:
    token_hash = hashlib.sha256(raw_refresh_token.encode()).hexdigest()
    token = await db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    if not token or not token.is_valid:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user = await db.scalar(select(User).where(User.id == token.user_id))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account is deactivated")

    token.revoked_at = datetime.now(timezone.utc)

    role_names = [ur.role.name for ur in user.user_roles]
    access_token = create_access_token(str(user.id), {"roles": role_names})

    new_raw = secrets.token_urlsafe(64)
    new_hash = hashlib.sha256(new_raw.encode()).hexdigest()
    new_expires = datetime.now(timezone.utc) + timedelta(
        days=config.auth.refresh_token_expire_days
    )

    db.add(RefreshToken(user_id=user.id, token_hash=new_hash, expires_at=new_expires))
    await db.commit()

    return access_token, new_raw
