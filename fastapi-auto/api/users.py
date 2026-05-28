from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies import require_permission
from models.refresh_token import RefreshToken
from models.user import User
from schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(require_permission("own_profile", "read")),
):
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_me(
    data: UserUpdate,
    current_user: User = Depends(require_permission("own_profile", "update")),
    db: AsyncSession = Depends(get_db),
):
    if data.email is not None:
        conflict = await db.scalar(
            select(User).where(User.email == data.email, User.id != current_user.id)
        )
        if conflict:
            raise HTTPException(status_code=400, detail="Email already taken")
        current_user.email = data.email

    if data.first_name is not None:
        current_user.first_name = data.first_name
    if data.last_name is not None:
        current_user.last_name = data.last_name
    if data.patronymic is not None:
        current_user.patronymic = data.patronymic

    current_user.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.delete("/me", status_code=204)
async def delete_me(
    current_user: User = Depends(require_permission("own_profile", "delete")),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    current_user.is_active = False
    current_user.deleted_at = now

    active_tokens = await db.scalars(
        select(RefreshToken).where(
            RefreshToken.user_id == current_user.id,
            RefreshToken.revoked_at.is_(None),
        )
    )
    for token in active_tokens:
        token.revoked_at = now

    await db.commit()
