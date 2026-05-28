from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.rbac import Action, Permission, Resource, Role


async def check_permission(
    role_names: list[str],
    resource_name: str,
    action_name: str,
    db: AsyncSession,
) -> bool:
    result = await db.scalar(
        select(Permission)
        .join(Role, Permission.role_id == Role.id)
        .join(Resource, Permission.resource_id == Resource.id)
        .join(Action, Permission.action_id == Action.id)
        .where(
            Role.name.in_(role_names),
            Resource.name == resource_name,
            Action.name == action_name,
            Permission.is_allowed.is_(True),
        )
    )
    return result is not None
