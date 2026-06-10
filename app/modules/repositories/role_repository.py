import logging
from sqlalchemy.dialects import mysql
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.utils.utils import to_snake_case

from ..models.db_models import Permission, Role
from ..schemas.role_schema import RoleCreate, RoleResponse, RoleSave, RoleUpdate

logger = logging.getLogger(__name__)


class RoleRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, role_id: int) -> Role | None:
        return self.session.execute(
            select(Role).where(Role.id == role_id)
        ).scalar_one_or_none()

    def get_by_name(self, name: str) -> Role | None:
        return self.session.execute(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(Role.name == name)
        ).scalar_one_or_none()

    def get_all(self, page: int, page_size: int) -> tuple[list[Role], int]:
        offset = (page - 1) * page_size
        total: int = self.session.execute(
            select(func.count()).select_from(Role)
        ).scalar()

        roles = self.session.execute(
            select(Role).offset(offset).limit(page_size)
        ).scalars().all()
        return list(roles), total

    def create(self, data: RoleSave) -> Role:
        role = Role(
            name= data.name,
            display_name=data.display_name,
            description=data.description,
            is_system_role=False,
        )
        self.session.add(role)
        self.session.flush()
        return role

    def update(self, role_id: int, data: RoleUpdate) -> Role | None:
        role = self.get_by_id(role_id)
        if role is None:
            return None
        role.name = to_snake_case(data.display_name)
        role.display_name = data.display_name
        self.session.flush()
        return role

    def delete(self, role_id: int) -> bool:
        role = self.get_by_id(role_id)
        if role is None:
            return False
        self.session.delete(role)
        self.session.flush()
        return True

    def get_permissions_by_names(self, names: list[str]) -> list[Permission]:
        """Return permissions that exist in the DB for the given names. Ignore unknown names."""
        if not names:
            return []
        condition =select(Permission).where(Permission.name.in_(names))
        return list(
            self.session.execute(
                condition
            ).scalars().all()
        )

    def get_roles_with_permissions(self, role_name: str, page: int, page_size: int) -> tuple[list[RoleResponse], int]:
        offset = (page - 1) * page_size
        condition = or_ (
            Role.name.ilike(f"%{role_name}%"),
            Role.display_name.ilike(f"%{role_name}%")
        )
        total: int = self.session.execute(
            select(func.count()).select_from(Role).where(condition)
        ).scalar()
        roles = self.session.execute(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(condition)
            .offset(offset)
            .limit(page_size)
        ).scalars().all()

       
        return roles, total
