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
from ..utils.utils import to_snake_case

logger = logging.getLogger(__name__)


class RoleService:

    def create(self, data: RoleCreate) -> RoleResponse:
        """
        Crea un nuevo rol.

        Args:
            data: Schema con el nombre del rol.

        Returns:
            RoleResponse con el rol creado.

        Raises:
            RoleAlreadyExistsException: Si ya existe un rol con ese nombre.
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
        Actualiza el nombre del rol.

        Args:
            role_id: ID del rol a actualizar.
            data: Schema con el nuevo nombre.

        Returns:
            RoleResponse con el rol actualizado.

        Raises:
            RoleNotFoundException: Si el rol no existe.
            RoleAlreadyExistsException: Si el nuevo nombre ya está en uso.
        """
        session: Session = SessionLocal()
        role_repo = RoleRepository(session)
        try:
            existing = role_repo.get_by_name(data.name)
            if existing and existing.id != role_id:
                raise RoleAlreadyExistsException(f"Rol '{data.name}' ya existe")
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
        Elimina un rol por ID.

        Args:
            role_id: ID del rol a eliminar.

        Raises:
            RoleNotFoundException: Si el rol no existe.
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
        Reemplaza completamente los permisos del rol con los permisos indicados.
        Los permisos de la lista que no existan en BD se ignoran silenciosamente.

        Args:
            data: Schema con el nombre del rol y la lista de nombres de permisos.

        Returns:
            RoleResponse con el rol actualizado.

        Raises:
            RoleNotFoundException: Si el rol indicado no existe.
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