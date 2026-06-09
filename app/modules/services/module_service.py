import logging
import unicodedata
from math import ceil

from sqlalchemy.orm import Session

from ..exceptions.module_exceptions import ModuleAlreadyExistsException, ModuleNotFoundException
from ..models.db import SessionLocal
from ..repositories.module_repository import ModuleRepository
from ..schemas.module_schema import ModuleCreate, ModulePaginatedResponse, ModuleResponse, ModuleUpdate
from ...utils.utils import to_snake_case
logger = logging.getLogger(__name__)


class ModuleService:

    def create(self, data: ModuleCreate) -> ModuleResponse:
        """
        Create a module and its 4 standard permissions in one transaction.

        Args:
            data: Schema with the module display_name.

        Returns:
            ModuleResponse with the created module.

        Raises:
            ModuleAlreadyExistsException: If a module with the generated name already exists.
        """
        session: Session = SessionLocal()
        module_repo = ModuleRepository(session)
        try:
            name = to_snake_case(data.display_name)
            if module_repo.get_by_name(name):
                raise ModuleAlreadyExistsException(
                    f"Módulo con nombre '{name}' ya existe"
                )
            module = module_repo.create(name, data.display_name, data.description)
            module_repo.create_module_permissions(module.id, module.name)
            session.commit()
            return ModuleResponse.model_validate(module)
        except ModuleAlreadyExistsException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_by_id(self, module_id: int) -> ModuleResponse:
        session: Session = SessionLocal()
        try:
            module_repo = ModuleRepository(session)
            module = module_repo.get_by_id(module_id)
            if not module:
                raise ModuleNotFoundException(f"Módulo {module_id} no encontrado")
            return ModuleResponse.model_validate(module)
        finally:
            session.close()

    def get_all(self, page: int, page_size: int) -> ModulePaginatedResponse:
        session: Session = SessionLocal()
        try:
            module_repo = ModuleRepository(session)
            modules, total_rows = module_repo.get_all(page, page_size)
            total_pages = ceil(total_rows / page_size) if total_rows > 0 else 0
            return ModulePaginatedResponse(
                rows=[ModuleResponse.model_validate(m) for m in modules],
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                total_rows=total_rows,
            )
        finally:
            session.close()

    def update(self, module_id: int, data: ModuleUpdate) -> ModuleResponse:
        """
        Update the module display_name.

        Args:
            module_id: ID of the module to update.
            data: Schema with the new display_name.

        Returns:
            ModuleResponse with the updated module.

        Raises:
            ModuleNotFoundException: If the module does not exist.
        """
        session: Session = SessionLocal()
        module_repo = ModuleRepository(session)
        try:
            module = module_repo.update(module_id, data)
            if module is None:
                raise ModuleNotFoundException(f"Módulo {module_id} no encontrado")
            session.commit()
            return ModuleResponse.model_validate(module)
        except ModuleNotFoundException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def delete(self, module_id: int) -> None:
        """
        Delete a module by ID.

        Args:
            module_id: ID of the module to delete.

        Raises:
            ModuleNotFoundException: If the module does not exist.
        """
        session: Session = SessionLocal()
        module_repo = ModuleRepository(session)
        try:
            deleted = module_repo.delete(module_id)
            if not deleted:
                raise ModuleNotFoundException(f"Módulo {module_id} no encontrado")
            session.commit()
        except ModuleNotFoundException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def search(self, search_text: str, page: int, page_size: int) -> ModulePaginatedResponse:
        session: Session = SessionLocal()
        try:
            module_repo = ModuleRepository(session)
            modules, total_rows = module_repo.get_by_filters(search_text, page, page_size)
            total_pages = ceil(total_rows / page_size) if total_rows > 0 else 0
            return ModulePaginatedResponse(
                rows=[ModuleResponse.model_validate(m) for m in modules],
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                total_rows=total_rows,
            )
        finally:
            session.close()
