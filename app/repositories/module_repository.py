import logging

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models.db_models import Modules, Permission
from ..schemas.module_schema import ModuleUpdate

logger = logging.getLogger(__name__)


class ModuleRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, module_id: int) -> Modules | None:
        return self.session.execute(
            select(Modules).where(Modules.id == module_id)
        ).scalar_one_or_none()

    def get_by_name(self, name: str) -> Modules | None:
        return self.session.execute(
            select(Modules).where(Modules.name == name)
        ).scalar_one_or_none()

    def get_all(self, page: int, page_size: int) -> tuple[list[Modules], int]:
        offset = (page - 1) * page_size
        total: int = self.session.execute(
            select(func.count()).select_from(Modules)
        ).scalar()
        modules = self.session.execute(
            select(Modules).offset(offset).limit(page_size)
        ).scalars().all()
        return list(modules), total

    def create(self, name: str, display_name: str, description: str | None = None) -> Modules:
        module = Modules(name=name, display_name=display_name, description=description)
        self.session.add(module)
        self.session.flush()
        return module

    def create_module_permissions(self, module_id: int, module_name: str) -> list[Permission]:
        """Create the 4 standard permissions (read, create, update, delete) for a module."""
        actions = ["read", "create", "update", "delete"]
        permissions = []
        for action in actions:
            perm = Permission(name=f"{module_name}.{action}", module_id=module_id)
            self.session.add(perm)
            permissions.append(perm)
        self.session.flush()
        return permissions

    def update(self, module_id: int, data: ModuleUpdate) -> Modules | None:
        module = self.get_by_id(module_id)
        if module is None:
            return None
        module.display_name = data.display_name
        module.description = data.description
        self.session.flush()
        return module

    def delete(self, module_id: int) -> bool:
        module = self.get_by_id(module_id)
        if module is None:
            return False
        self.session.delete(module)
        self.session.flush()
        return True

    def get_by_filters(self, search: str, page: int, page_size: int) -> tuple[list[Modules], int]:
        offset = (page - 1) * page_size
        condition = or_(
            Modules.name.ilike(f"%{search}%"),
            Modules.description.ilike(f"%{search}%"),
        )
        base_query = select(Modules).where(condition)
        count_query = select(func.count()).select_from(Modules).where(condition)
        total: int = self.session.execute(count_query).scalar()
        modules = self.session.execute(
            base_query.offset(offset).limit(page_size)
        ).scalars().all()
        return list(modules), total
