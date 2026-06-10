import logging
from math import ceil

from sqlalchemy.orm import Session

from ..exceptions.role_exceptions import RoleAlreadyExistsException, RoleNotFoundException
from ..models.db import SessionLocal
from ..repositories.role_repository import RoleRepository
from ..schemas.role_schema import (
    AssignPermissionsRequest,
    RoleCreate,
    RolePaginatedResponse,    
    RoleResponse,
    RoleSave,
    RoleUpdate,
)
from ...utils.utils import to_snake_case

logger = logging.getLogger(__name__)


class RoleService:

    def create(self, data: RoleCreate) -> RoleResponse:
        """
        Create a new role.

        Args:
            data: Schema with the role name.

        Returns:
            RoleResponse with the created role.

        Raises:
            RoleAlreadyExistsException: If a role with that name already exists.
        """
        session: Session = SessionLocal()
        role_repo = RoleRepository(session)
        name = to_snake_case(data.display_name)

        try:
            if role_repo.get_by_name(name):
                raise RoleAlreadyExistsException(f"Rol '{name}' ya existe")
            
            role_save = RoleSave(**data.model_dump(), name=name)
            role = role_repo.create(role_save)
            session.commit()
            return RoleResponse.model_validate(role)
        except RoleAlreadyExistsException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_by_id(self, role_id: int) -> RoleResponse:
        session: Session = SessionLocal()
        try:
            role_repo = RoleRepository(session)
            role = role_repo.get_by_id(role_id)
            if not role:
                raise RoleNotFoundException(f"Rol {role_id} no encontrado")
            return RoleResponse.model_validate(role)
        finally:
            session.close()
    
    def get_by_name(self, name: str) -> RoleResponse:
        session: Session = SessionLocal()
        try:
            role_repo = RoleRepository(session)
            role = role_repo.get_by_name(name)
            if not role:
                raise RoleNotFoundException(f"Rol '{name}' no encontrado")
            return RoleResponse.model_validate(role)
        finally:
            session.close()

    def get_all(self, page: int, page_size: int) -> RolePaginatedResponse:
        session: Session = SessionLocal()
        try:
            role_repo = RoleRepository(session)
            roles, total_rows = role_repo.get_all(page, page_size)
            total_pages = ceil(total_rows / page_size) if total_rows > 0 else 0
            return RolePaginatedResponse(
                rows=[RoleResponse.model_validate(r) for r in roles],
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                total_rows=total_rows,
            )
        finally:
            session.close()

    def update(self, role_id: int, data: RoleUpdate) -> RoleResponse:
        """
        Update the role name.

        Args:
            role_id: ID of the role to update.
            data: Schema with the new name.

        Returns:
            RoleResponse with the updated role.

        Raises:
            RoleNotFoundException: If the role does not exist.
            RoleAlreadyExistsException: If the new name is already in use.
        """
        session: Session = SessionLocal()
        role_repo = RoleRepository(session)
        try:
            existing = role_repo.get_by_name(to_snake_case(data.display_name))
            if existing and existing.id != role_id:
                raise RoleAlreadyExistsException(f"Rol '{data.display_name}' ya existe")
            role = role_repo.update(role_id, data)
            if role is None:
                raise RoleNotFoundException(f"Rol {role_id} no encontrado")
            session.commit()
            return RoleResponse.model_validate(role)
        except (RoleNotFoundException, RoleAlreadyExistsException):
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def delete(self, role_id: int) -> None:
        """
        Delete a role by ID.

        Args:
            role_id: ID of the role to delete.

        Raises:
            RoleNotFoundException: If the role does not exist.
        """
        session: Session = SessionLocal()
        role_repo = RoleRepository(session)
        try:
            deleted = role_repo.delete(role_id)
            if not deleted:
                raise RoleNotFoundException(f"Rol {role_id} no encontrado")
            session.commit()
        except RoleNotFoundException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def assign_permissions(self, data: AssignPermissionsRequest) -> RoleResponse:
        """
        Fully replace role permissions with the provided permission list.
        Permissions that do not exist in the DB are silently ignored.

        Args:
            data: Schema with the role name and a list of permission names.

        Returns:
            RoleResponse with the updated role.

        Raises:
            RoleNotFoundException: If the specified role does not exist.
        """
        session: Session = SessionLocal()
        role_repo = RoleRepository(session)
        try:
            role = role_repo.get_by_name(data.role)
            if not role:
                raise RoleNotFoundException(f"Rol '{data.role}' no encontrado")
            permissions = role_repo.get_permissions_by_names(data.permissions)
            role.permissions = permissions
            session.flush()
            session.commit()
            return RoleResponse(
                id=role.id,
                name=role.name,
                display_name=role.display_name,
                description=role.description,
                permissions=[perm.name for perm in role.permissions]
            )
        except RoleNotFoundException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_roles_with_permissions(self, role_name: str, page:int, page_size:int) -> RolePaginatedResponse:
        session: Session = SessionLocal()
        role_repo = RoleRepository(session)
        try:
            roles, total = role_repo.get_roles_with_permissions(role_name, page, page_size)
            result = [RoleResponse(
                id=role.id,
                display_name=role.display_name,
                name=role.name,
                description=role.description,
                permissions=[perm.name for perm in role.permissions]
            ) for role in roles]
        
            return RolePaginatedResponse(
                rows=result,
                page=page,
                page_size=page_size,
                total_pages=(total + page_size - 1) // page_size,
                total_rows=total
            )
        finally:
            session.close()