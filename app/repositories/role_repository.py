import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..models.db_models import Permission, Role
from ..schemas.role_schema import RoleCreate, RoleUpdate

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

    def create(self, data: RoleCreate) -> Role:
        role = Role(
            name=data.name,
            display_name=data.name,
            is_system_role=False,
        )
        self.session.add(role)
        self.session.flush()
        return role

    def update(self, role_id: int, data: RoleUpdate) -> Role | None:
        role = self.get_by_id(role_id)
        if role is None:
            return None
        role.name = data.name
        role.display_name = data.name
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
        """Retorna los permisos que existen en BD con los nombres dados. Ignora los que no existen."""
        if not names:
            return []
        return list(
            self.session.execute(
                select(Permission).where(Permission.name.in_(names))
            ).scalars().all()
        )
