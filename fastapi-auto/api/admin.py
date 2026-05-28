import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from dependencies import require_permission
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
    UserRoleAssign,
)
from services import admin_service

router = APIRouter(prefix="/admin", tags=["admin"])

_read_rm = Depends(require_permission("role_management", "read"))
_create_rm = Depends(require_permission("role_management", "create"))
_update_rm = Depends(require_permission("role_management", "update"))
_delete_rm = Depends(require_permission("role_management", "delete"))
_read_ul = Depends(require_permission("user_list", "read"))


# ── Users ──────────────────────────────────────────────────────────────────

@router.get("/users", response_model=list[UserAdminResponse], dependencies=[_read_ul])
async def list_users(db: AsyncSession = Depends(get_db)):
    return await admin_service.get_all_users(db)


@router.post("/users/{user_id}/roles", status_code=201, dependencies=[_update_rm])
async def assign_role(
    user_id: uuid.UUID,
    data: UserRoleAssign,
    db: AsyncSession = Depends(get_db),
):
    await admin_service.assign_role(user_id, data.role_id, db)
    return {"detail": "Role assigned"}


@router.delete(
    "/users/{user_id}/roles/{role_id}", status_code=204, dependencies=[_update_rm]
)
async def remove_role(
    user_id: uuid.UUID,
    role_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    await admin_service.remove_role(user_id, role_id, db)


# ── Roles ──────────────────────────────────────────────────────────────────

@router.get("/roles", response_model=list[RoleResponse], dependencies=[_read_rm])
async def list_roles(db: AsyncSession = Depends(get_db)):
    return await admin_service.get_roles(db)


@router.post("/roles", response_model=RoleResponse, status_code=201, dependencies=[_create_rm])
async def create_role(data: RoleCreate, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_role(data, db)


@router.delete("/roles/{role_id}", status_code=204, dependencies=[_delete_rm])
async def delete_role(role_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await admin_service.delete_role(role_id, db)


# ── Resources ──────────────────────────────────────────────────────────────

@router.get("/resources", response_model=list[ResourceResponse], dependencies=[_read_rm])
async def list_resources(db: AsyncSession = Depends(get_db)):
    return await admin_service.get_resources(db)


@router.post(
    "/resources", response_model=ResourceResponse, status_code=201, dependencies=[_create_rm]
)
async def create_resource(data: ResourceCreate, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_resource(data, db)


@router.delete("/resources/{resource_id}", status_code=204, dependencies=[_delete_rm])
async def delete_resource(resource_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await admin_service.delete_resource(resource_id, db)


# ── Actions ────────────────────────────────────────────────────────────────

@router.get("/actions", response_model=list[ActionResponse], dependencies=[_read_rm])
async def list_actions(db: AsyncSession = Depends(get_db)):
    return await admin_service.get_actions(db)


@router.post(
    "/actions", response_model=ActionResponse, status_code=201, dependencies=[_create_rm]
)
async def create_action(data: ActionCreate, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_action(data, db)


@router.delete("/actions/{action_id}", status_code=204, dependencies=[_delete_rm])
async def delete_action(action_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await admin_service.delete_action(action_id, db)


# ── Permissions ────────────────────────────────────────────────────────────

@router.get("/permissions", response_model=list[PermissionResponse], dependencies=[_read_rm])
async def list_permissions(db: AsyncSession = Depends(get_db)):
    return await admin_service.get_permissions(db)


@router.post(
    "/permissions", response_model=PermissionResponse, status_code=201, dependencies=[_create_rm]
)
async def create_permission(data: PermissionCreate, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_permission(data, db)


@router.put(
    "/permissions/{perm_id}", response_model=PermissionResponse, dependencies=[_update_rm]
)
async def update_permission(
    perm_id: uuid.UUID, data: PermissionUpdate, db: AsyncSession = Depends(get_db)
):
    return await admin_service.update_permission(perm_id, data, db)


@router.delete("/permissions/{perm_id}", status_code=204, dependencies=[_delete_rm])
async def delete_permission(perm_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    await admin_service.delete_permission(perm_id, db)
