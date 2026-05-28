from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import hash_password
from models.rbac import Action, Permission, Resource, Role, UserRole
from models.user import User

_ROLES = [
    {"name": "admin", "description": "Full access to all resources"},
    {"name": "moderator", "description": "Manage user content"},
    {"name": "user", "description": "Basic access to own profile"},
]

_RESOURCES = [
    {"name": "own_profile", "description": "User's own profile"},
    {"name": "user_list", "description": "List of all users"},
    {"name": "role_management", "description": "Role management"},
    {"name": "admin_panel", "description": "Admin panel"},
]

_ACTIONS = [
    {"name": "read", "description": "Read resource"},
    {"name": "create", "description": "Create resource"},
    {"name": "update", "description": "Update resource"},
    {"name": "delete", "description": "Delete resource"},
]

# (role, resource, action, is_allowed)
_PERMISSIONS: list[tuple[str, str, str, bool]] = [
    ("user", "own_profile", "read", True),
    ("user", "own_profile", "update", True),
    ("user", "own_profile", "delete", True),
    ("user", "user_list", "read", False),
    ("moderator", "own_profile", "read", True),
    ("moderator", "own_profile", "update", True),
    ("moderator", "own_profile", "delete", True),
    ("moderator", "user_list", "read", True),
    ("moderator", "role_management", "read", False),
    ("moderator", "role_management", "update", False),
    ("admin", "own_profile", "read", True),
    ("admin", "own_profile", "update", True),
    ("admin", "own_profile", "delete", True),
    ("admin", "user_list", "read", True),
    ("admin", "user_list", "update", True),
    ("admin", "user_list", "delete", True),
    ("admin", "role_management", "read", True),
    ("admin", "role_management", "create", True),
    ("admin", "role_management", "update", True),
    ("admin", "role_management", "delete", True),
    ("admin", "admin_panel", "read", True),
    ("admin", "admin_panel", "update", True),
]

# (email, password, first_name, last_name, role_name)
_TEST_USERS: list[tuple[str, str, str, str, str]] = [
    ("admin@test.com", "Admin1234!", "Алексей", "Админов", "admin"),
    ("moderator@test.com", "Moder1234!", "Мария", "Модерова", "moderator"),
    ("user@test.com", "User1234!", "Иван", "Иванов", "user"),
]


async def seed_initial_data(db: AsyncSession) -> None:
    role_map: dict[str, Role] = {}
    for r in _ROLES:
        obj = await db.scalar(select(Role).where(Role.name == r["name"]))
        if not obj:
            obj = Role(**r)
            db.add(obj)
            await db.flush()
        role_map[obj.name] = obj

    resource_map: dict[str, Resource] = {}
    for r in _RESOURCES:
        obj = await db.scalar(select(Resource).where(Resource.name == r["name"]))
        if not obj:
            obj = Resource(**r)
            db.add(obj)
            await db.flush()
        resource_map[obj.name] = obj

    action_map: dict[str, Action] = {}
    for a in _ACTIONS:
        obj = await db.scalar(select(Action).where(Action.name == a["name"]))
        if not obj:
            obj = Action(**a)
            db.add(obj)
            await db.flush()
        action_map[obj.name] = obj

    for role_name, resource_name, action_name, is_allowed in _PERMISSIONS:
        role = role_map.get(role_name)
        resource = resource_map.get(resource_name)
        action = action_map.get(action_name)
        if not (role and resource and action):
            continue
        existing = await db.scalar(
            select(Permission).where(
                Permission.role_id == role.id,
                Permission.resource_id == resource.id,
                Permission.action_id == action.id,
            )
        )
        if not existing:
            db.add(
                Permission(
                    role_id=role.id,
                    resource_id=resource.id,
                    action_id=action.id,
                    is_allowed=is_allowed,
                )
            )

    for email, password, first_name, last_name, role_name in _TEST_USERS:
        existing_user = await db.scalar(select(User).where(User.email == email))
        if not existing_user:
            user = User(
                first_name=first_name,
                last_name=last_name,
                email=email,
                hashed_password=hash_password(password),
            )
            db.add(user)
            await db.flush()
            role = role_map.get(role_name)
            if role:
                db.add(UserRole(user_id=user.id, role_id=role.id))

    await db.commit()
