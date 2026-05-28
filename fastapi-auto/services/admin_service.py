import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.rbac import Action, Permission, Resource, Role, UserRole
from models.user import User
from schemas.admin import (
    ActionCreate,
    ActionResponse,
    PermissionCreate,
    PermissionResponse,
    PermissionUpdate,
    ResourceCreate,
    ResourceResponse,
    RoleCreate,
    RoleResponse,
    UserAdminResponse,
)


# ── Users ──────────────────────────────────────────────────────────────────

async def get_all_users(db: AsyncSession) -> list[UserAdminResponse]:
    users = await db.scalars(select(User).order_by(User.created_at))
    return [
        UserAdminResponse(
            id=u.id,
            first_name=u.first_name,
            last_name=u.last_name,
            patronymic=u.patronymic,
            email=u.email,
            is_active=u.is_active,
            roles=[ur.role.name for ur in u.user_roles],
            created_at=u.created_at,
        )
        for u in users
    ]


async def assign_role(user_id: uuid.UUID, role_id: uuid.UUID, db: AsyncSession) -> None:
    user = await db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role = await db.scalar(select(Role).where(Role.id == role_id))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    existing = await db.scalar(
        select(UserRole).where(
            UserRole.user_id == user_id, UserRole.role_id == role_id
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Role already assigned")

    db.add(UserRole(user_id=user_id, role_id=role_id))
    await db.commit()


async def remove_role(user_id: uuid.UUID, role_id: uuid.UUID, db: AsyncSession) -> None:
    ur = await db.scalar(
        select(UserRole).where(
            UserRole.user_id == user_id, UserRole.role_id == role_id
        )
    )
    if not ur:
        raise HTTPException(status_code=404, detail="Assignment not found")
    await db.delete(ur)
    await db.commit()


# ── Roles ──────────────────────────────────────────────────────────────────

async def get_roles(db: AsyncSession) -> list[RoleResponse]:
    roles = await db.scalars(select(Role).order_by(Role.name))
    return [RoleResponse.model_validate(r) for r in roles]


async def create_role(data: RoleCreate, db: AsyncSession) -> RoleResponse:
    existing = await db.scalar(select(Role).where(Role.name == data.name))
    if existing:
        raise HTTPException(status_code=409, detail="Role already exists")
    role = Role(name=data.name, description=data.description)
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return RoleResponse.model_validate(role)


async def delete_role(role_id: uuid.UUID, db: AsyncSession) -> None:
    role = await db.scalar(select(Role).where(Role.id == role_id))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    await db.delete(role)
    await db.commit()


# ── Resources ──────────────────────────────────────────────────────────────

async def get_resources(db: AsyncSession) -> list[ResourceResponse]:
    resources = await db.scalars(select(Resource).order_by(Resource.name))
    return [ResourceResponse.model_validate(r) for r in resources]


async def create_resource(data: ResourceCreate, db: AsyncSession) -> ResourceResponse:
    existing = await db.scalar(select(Resource).where(Resource.name == data.name))
    if existing:
        raise HTTPException(status_code=409, detail="Resource already exists")
    resource = Resource(name=data.name, description=data.description)
    db.add(resource)
    await db.commit()
    await db.refresh(resource)
    return ResourceResponse.model_validate(resource)


async def delete_resource(resource_id: uuid.UUID, db: AsyncSession) -> None:
    resource = await db.scalar(select(Resource).where(Resource.id == resource_id))
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    await db.delete(resource)
    await db.commit()


# ── Actions ────────────────────────────────────────────────────────────────

async def get_actions(db: AsyncSession) -> list[ActionResponse]:
    actions = await db.scalars(select(Action).order_by(Action.name))
    return [ActionResponse.model_validate(a) for a in actions]


async def create_action(data: ActionCreate, db: AsyncSession) -> ActionResponse:
    existing = await db.scalar(select(Action).where(Action.name == data.name))
    if existing:
        raise HTTPException(status_code=409, detail="Action already exists")
    action = Action(name=data.name, description=data.description)
    db.add(action)
    await db.commit()
    await db.refresh(action)
    return ActionResponse.model_validate(action)


async def delete_action(action_id: uuid.UUID, db: AsyncSession) -> None:
    action = await db.scalar(select(Action).where(Action.id == action_id))
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    await db.delete(action)
    await db.commit()


# ── Permissions ────────────────────────────────────────────────────────────

def _perm_to_response(p: Permission) -> PermissionResponse:
    return PermissionResponse(
        id=p.id,
        role_id=p.role_id,
        role_name=p.role.name,
        resource_id=p.resource_id,
        resource_name=p.resource.name,
        action_id=p.action_id,
        action_name=p.action.name,
        is_allowed=p.is_allowed,
    )


async def get_permissions(db: AsyncSession) -> list[PermissionResponse]:
    perms = await db.scalars(
        select(Permission).options(
            selectinload(Permission.role),
            selectinload(Permission.resource),
            selectinload(Permission.action),
        )
    )
    return [_perm_to_response(p) for p in perms]


async def create_permission(data: PermissionCreate, db: AsyncSession) -> PermissionResponse:
    for model, field_id, label in (
        (Role, data.role_id, "Role"),
        (Resource, data.resource_id, "Resource"),
        (Action, data.action_id, "Action"),
    ):
        if not await db.scalar(select(model).where(model.id == field_id)):
            raise HTTPException(status_code=404, detail=f"{label} not found")

    existing = await db.scalar(
        select(Permission).where(
            Permission.role_id == data.role_id,
            Permission.resource_id == data.resource_id,
            Permission.action_id == data.action_id,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Permission already exists")

    perm = Permission(
        role_id=data.role_id,
        resource_id=data.resource_id,
        action_id=data.action_id,
        is_allowed=data.is_allowed,
    )
    db.add(perm)
    await db.flush()

    perm = await db.scalar(
        select(Permission)
        .where(Permission.id == perm.id)
        .options(
            selectinload(Permission.role),
            selectinload(Permission.resource),
            selectinload(Permission.action),
        )
    )
    await db.commit()
    return _perm_to_response(perm)


async def update_permission(
    perm_id: uuid.UUID, data: PermissionUpdate, db: AsyncSession
) -> PermissionResponse:
    perm = await db.scalar(
        select(Permission)
        .where(Permission.id == perm_id)
        .options(
            selectinload(Permission.role),
            selectinload(Permission.resource),
            selectinload(Permission.action),
        )
    )
    if not perm:
        raise HTTPException(status_code=404, detail="Permission not found")
    perm.is_allowed = data.is_allowed
    await db.commit()
    return _perm_to_response(perm)


async def delete_permission(perm_id: uuid.UUID, db: AsyncSession) -> None:
    perm = await db.scalar(select(Permission).where(Permission.id == perm_id))
    if not perm:
        raise HTTPException(status_code=404, detail="Permission not found")
    await db.delete(perm)
    await db.commit()
