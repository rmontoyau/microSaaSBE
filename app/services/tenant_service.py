import logging
from math import ceil
import traceback
from sqlalchemy.orm import Session

from schemas.user_schema import UserCreate, UserCreate, UserResponse
from schemas.user_schema import UserResponse
from exceptions.tenant_exceptions import (
    TenantAlreadyExistsException,
    TenantCreationException,
    TenantNotFoundException,
)
from exceptions.user_exceptions import UserAlreadyExistsException
from models.db import SessionLocal
from repositories.tenant_repository import TenantRepository
from repositories.user_repository import UserRepository
from schemas.tenant_schema import (
    TenantPaginatedResponse,
    TenantResponse,
    TenantUpdate,
    TenantWithOwnerCreate,
)
from utils.utils import generate_activation_token, generate_uuid

logger = logging.getLogger(__name__)


class TenantService:

    def create(self, data: TenantWithOwnerCreate) -> TenantResponse:
        """
        Crea un tenant y su usuario owner en una única transacción.

        Args:
            data: Schema validado con datos del tenant y del usuario owner.

        Returns:
            TenantResponse con el tenant creado.

        Raises:
            TenantAlreadyExistsException: Si ya existe un tenant con el email o nombre indicado.
            UserAlreadyExistsException: Si ya existe un usuario con el email del owner.
            TenantCreationException: Si falla la escritura en base de datos.
        """
        session: Session = SessionLocal()
        tenant_repo = TenantRepository(session)
        user_repo = UserRepository(session)

        try:
            if tenant_repo.get_by_email(str(data.tenant.email)):
                raise TenantAlreadyExistsException(
                    f"Tenant con email {data.tenant.email} ya existe"
                )
            if tenant_repo.get_by_name(data.tenant.name):
                raise TenantAlreadyExistsException(
                    f"Tenant con nombre {data.tenant.name} ya existe"
                )
            if user_repo.get_by_email(str(data.user.email)):
                raise UserAlreadyExistsException(
                    f"Usuario con email {data.user.email} ya existe"
                )

            try:
                tenant = tenant_repo.create(
                    {
                        "uuid": generate_uuid(),
                        "name": data.tenant.name,
                        "email": str(data.tenant.email),
                        "status": 0,
                        "is_individual": True,
                    }
                )
                user = user_repo.create(
                    {
                        "uuid": generate_uuid(),
                        "name": data.user.name,
                        "email": str(data.user.email),
                        "status": "pending",
                        "is_system_user": False,
                        "activation_token": generate_activation_token(
                            str(data.user.email), data.user.name
                        ),
                        "auth_provider": None,
                        "auth_provider_user_id": None,
                        "last_login": None,
                    }
                )
                user_repo.add_user_to_tenant(user.id, tenant.id)
                session.commit()
                return TenantResponse.model_validate(tenant)
            except Exception as e:
                session.rollback()
                print(traceback.format_exc())
                raise TenantCreationException(str(e)) from e
        finally:
            session.close()
    
    def create_tenant_user(self, data: UserCreate, tenant_id: int) -> UserResponse:
        """
        Crea un usuario para un tenant existente.

        Args:
            data: Schema validado con datos del usuario.
            tenant_id: ID del tenant al que se asociará el usuario.


        Returns:
            TenantResponse con el tenant creado.

        Raises:
            TenantAlreadyExistsException: Si ya existe un tenant con el email o nombre indicado.
            UserAlreadyExistsException: Si ya existe un usuario con el email del owner.
            TenantCreationException: Si falla la escritura en base de datos.
        """
        session: Session = SessionLocal()
        tenant_repo = TenantRepository(session)
        user_repo = UserRepository(session)

        try:

            if user_repo.get_by_email(str(data.email)):
                raise UserAlreadyExistsException(
                    f"Usuario con email {data.email} ya existe"
                )

            try:
                tenant = tenant_repo.get_by_id(tenant_id)
                if not tenant:
                    raise TenantNotFoundException(f"Tenant {tenant_id} no encontrado")
                
                user = user_repo.create(
                    {
                        "uuid": generate_uuid(),
                        "name": data.name,
                        "email": str(data.email),
                        "status": "pending",
                        "is_system_user": False,
                        "activation_token": generate_activation_token(
                            str(data.email), data.name
                        ),
                        "auth_provider": None,
                        "auth_provider_user_id": None,
                        "last_login": None,
                    }
                )
                user_repo.add_user_to_tenant(user.id, tenant.id)
                session.commit()
                return TenantResponse.model_validate(tenant)
            except Exception as e:
                session.rollback()
                print(traceback.format_exc())
                raise TenantCreationException(str(e)) from e
        finally:
            session.close()

    def get_by_id(self, tenant_id: int) -> TenantResponse:
        session: Session = SessionLocal()
        try:
            tenant_repo = TenantRepository(session)
            tenant = tenant_repo.get_by_id(tenant_id)
            if not tenant:
                raise TenantNotFoundException(f"Tenant {tenant_id} no encontrado")
            return TenantResponse.model_validate(tenant)
        finally:
            session.close()

    def get_all(self, page: int, page_size: int) -> TenantPaginatedResponse:
        session: Session = SessionLocal()
        try:
            tenant_repo = TenantRepository(session)
            tenants, total_rows = tenant_repo.get_all(page, page_size)
            total_pages = ceil(total_rows / page_size) if total_rows > 0 else 0
            return TenantPaginatedResponse(
                rows=[TenantResponse.model_validate(t) for t in tenants],
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                total_rows=total_rows,
            )
        finally:
            session.close()

    def update(self, tenant_id: int, data: TenantUpdate) -> TenantResponse:
        """
        Actualiza los campos no-nulos del tenant.

        Args:
            tenant_id: Identificador del tenant a actualizar.
            data: Schema con los campos a modificar (solo los no-None se aplican).

        Returns:
            TenantResponse con el tenant actualizado.

        Raises:
            TenantNotFoundException: Si el tenant no existe.
            TenantAlreadyExistsException: Si el nuevo email o nombre ya pertenece a otro tenant.
        """
        session: Session = SessionLocal()
        tenant_repo = TenantRepository(session)
        try:
            tenant = tenant_repo.get_by_id(tenant_id)
            if not tenant:
                raise TenantNotFoundException(f"Tenant {tenant_id} no encontrado")

            if data.email is not None and str(data.email) != tenant.email:
                if tenant_repo.get_by_email(str(data.email)):
                    raise TenantAlreadyExistsException(
                        f"Tenant con email {data.email} ya existe"
                    )

            if data.name is not None and data.name != tenant.name:
                if tenant_repo.get_by_name(data.name):
                    raise TenantAlreadyExistsException(
                        f"Tenant con nombre {data.name} ya existe"
                    )

            update_data = {
                k: v for k, v in data.model_dump().items() if v is not None
            }
            tenant_repo.update(tenant, update_data)
            session.commit()
            return TenantResponse.model_validate(tenant)
        except (TenantNotFoundException, TenantAlreadyExistsException):
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def search(
        self, search_text: str, page: int, page_size: int
    ) -> TenantPaginatedResponse:
        session: Session = SessionLocal()
        try:
            tenant_repo = TenantRepository(session)
            tenants, total_rows = tenant_repo.get_by_filters(
                search_text, page, page_size
            )
            total_pages = ceil(total_rows / page_size) if total_rows > 0 else 0
            return TenantPaginatedResponse(
                rows=[TenantResponse.model_validate(t) for t in tenants],
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                total_rows=total_rows,
            )
        finally:
            session.close()
