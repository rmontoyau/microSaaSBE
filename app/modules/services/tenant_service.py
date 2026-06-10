import logging
from math import ceil
import traceback
from sqlalchemy.orm import Session

from ..exceptions.tenant_exceptions import (
    TenantAlreadyExistsException,
    TenantCreationException,
    TenantNotFoundException,
)
from ..exceptions.user_exceptions import UserAlreadyExistsException
from ..models.db import SessionLocal
from ..repositories.tenant_repository import TenantRepository
from ..repositories.user_repository import UserRepository
from ..schemas.tenant_schema import (
    TenantPaginatedResponse,
    TenantResponse,
    TenantUpdate,
    TenantWithOwnerCreate,
    TenantActivationRequest,
)
from ..repositories.role_repository import RoleRepository
from ..schemas.user_schema import UserCreate, UserResponse
from ...utils.utils import generate_activation_token, generate_uuid
from ..models.enums import TenantRoleType, TenantStatus, UserStatus
logger = logging.getLogger(__name__)


class TenantService:

    def create(self, data: TenantWithOwnerCreate) -> TenantResponse:
        """
        Create a tenant and its owner user in a single transaction.

        Args:
            data: Validated schema with tenant and owner user data.

        Returns:
            TenantResponse with the created tenant.

        Raises:
            TenantAlreadyExistsException: If a tenant with the given email or name already exists.
            UserAlreadyExistsException: If a user with the owner email already exists.
            TenantCreationException: If the database write fails.
        """
        session: Session = SessionLocal()
        tenant_repo = TenantRepository(session)
        user_repo = UserRepository(session)
        role_repo = RoleRepository(session)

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
                role = role_repo.get_by_name(TenantRoleType.OWNER.value)
                tenant = tenant_repo.create(
                    {
                        "uuid": generate_uuid(),
                        "name": data.tenant.name,
                        "email": str(data.tenant.email),
                        "status": TenantStatus.INACTIVE.value,
                        "activation_token": generate_activation_token(
                            str(data.tenant.email), data.tenant.name
                        ),

                    }
                )
                user = user_repo.create(
                    {
                        "uuid": generate_uuid(),
                        "name": data.user.name,
                        "email": str(data.user.email),
                        "status": UserStatus.PENDING.value,
                        "is_system_user": False,
                        "activation_token": generate_activation_token(
                            str(data.user.email), data.user.name
                        ),
                        "auth_provider": None,
                        "auth_provider_user_id": None,
                        "last_login": None,
                        "role_id": role.id if role else None,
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
    
    def create_tenant_user(self, data: UserCreate, tenant_id: int) -> TenantResponse:
        """
        Create a user for an existing tenant.

        Args:
            data: Validated schema with user data.
            tenant_id: ID of the tenant to associate the user with.


        Returns:
            TenantResponse with the tenant.

        Raises:
            UserAlreadyExistsException: If a user with that email already exists.
            TenantNotFoundException: If the tenant does not exist.
            TenantCreationException: If the database write fails.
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
                        "status": UserStatus.PENDING.value,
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
        Update non-null tenant fields.

        Args:
            tenant_id: Identifier of the tenant to update.
            data: Schema with fields to modify (only non-None values are applied).

        Returns:
            TenantResponse with the updated tenant.

        Raises:
            TenantNotFoundException: If the tenant does not exist.
            TenantAlreadyExistsException: If the new email or name already belongs to another tenant.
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

    def activate(self, data: TenantActivationRequest) -> TenantResponse:
        """
        Activate a tenant and its owner user using the provided token.

        Args:
            data: Schema with tenant UUID and activation token.
        Returns:
            TenantResponse with the activated tenant.
        """
        session: Session = SessionLocal()
        tenant_repo = TenantRepository(session)
        try:
            tenant = tenant_repo.get_by_uuid(data.tenant_uuid)
            if not tenant:
                raise TenantNotFoundException(f"Tenant '{data.tenant_uuid}' no encontrado")
            if tenant.activation_token != data.token:
                raise TenantNotFoundException("Token de activación inválido")
            tenant.status = TenantStatus.ACTIVE.value
            tenant.activation_token = None
            tenant_repo.update(tenant, {"status": tenant.status, "activation_token": None})
            session.commit()
            return TenantResponse.model_validate(tenant)
        except TenantNotFoundException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()