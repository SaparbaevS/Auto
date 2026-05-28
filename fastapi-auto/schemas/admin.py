import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


# ── Users ──────────────────────────────────────────────────────────────────

class UserAdminResponse(BaseModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    patronymic: Optional[str]
    email: str
    is_active: bool
    roles: list[str]
    created_at: datetime


# ── Roles ──────────────────────────────────────────────────────────────────

class RoleCreate(BaseModel):
    name: str
    description: str = ""


class RoleResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    description: str


# ── Resources ──────────────────────────────────────────────────────────────

class ResourceCreate(BaseModel):
    name: str
    description: str = ""


class ResourceResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    description: str


# ── Actions ────────────────────────────────────────────────────────────────

class ActionCreate(BaseModel):
    name: str
    description: str = ""


class ActionResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    description: str


# ── Permissions ────────────────────────────────────────────────────────────

class PermissionCreate(BaseModel):
    role_id: uuid.UUID
    resource_id: uuid.UUID
    action_id: uuid.UUID
    is_allowed: bool = True


class PermissionUpdate(BaseModel):
    is_allowed: bool


class PermissionResponse(BaseModel):
    id: uuid.UUID
    role_id: uuid.UUID
    role_name: str
    resource_id: uuid.UUID
    resource_name: str
    action_id: uuid.UUID
    action_name: str
    is_allowed: bool


# ── User role assignment ────────────────────────────────────────────────────

class UserRoleAssign(BaseModel):
    role_id: uuid.UUID
