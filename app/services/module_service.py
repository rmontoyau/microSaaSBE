import logging
import unicodedata
from math import ceil

from sqlalchemy.orm import Session

from ..exceptions.module_exceptions import ModuleAlreadyExistsException, ModuleNotFoundException
from ..models.db import SessionLocal
from ..repositories.module_repository import ModuleRepository
from ..schemas.module_schema import ModuleCreate, ModulePaginatedResponse, ModuleResponse, ModuleUpdate

logger = logging.getLogger(__name__)


def _to_module_name(display_name: str) -> str:
    """Convierte display_name a name: elimina tildes, pasa a minúsculas y reemplaza espacios por _."""
    normalized = unicodedata.normalize("NFD", display_name)
    without_accents = "".join(c for c in normalized if unicodedata.category(c) != "Mn")
    return without_accents.lower().replace(" ", "_")


class ModuleService:

    def create(self, data: ModuleCreate) -> ModuleResponse:
        """
        Crea un módulo y sus 4 permisos estándar en una única transacción.

        Args:
            data: Schema con display_name del módulo.

        Returns:
            ModuleResponse con el módulo creado.

        Raises:
            ModuleAlreadyExistsException: Si ya existe un módulo con el mismo name generado.
        """
        session: Session = SessionLocal()
        module_repo = ModuleRepository(session)
        try:
            name = _to_module_name(data.display_name)
            if module_repo.get_by_name(name):
                raise ModuleAlreadyExistsException(
                    f"Módulo con nombre '{name}' ya existe"
                )
            module = module_repo.create(name, data.display_name)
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
        Actualiza el display_name del módulo.

        Args:
            module_id: ID del módulo a actualizar.
            data: Schema con el nuevo display_name.

        Returns:
            ModuleResponse con el módulo actualizado.

        Raises:
            ModuleNotFoundException: Si el módulo no existe.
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
        Elimina un módulo por ID.

        Args:
            module_id: ID del módulo a eliminar.

        Raises:
            ModuleNotFoundException: Si el módulo no existe.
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
