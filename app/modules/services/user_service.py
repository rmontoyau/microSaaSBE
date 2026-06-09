import logging
from math import ceil

from sqlalchemy.orm import Session

from ..exceptions.user_exceptions import (
    ForbiddenResourceException,
    UserAlreadyExistsException,
    UserCreationException,
    UserNotFoundException,
)
from ..models.db import SessionLocal
from ..repositories.user_repository import UserRepository
from ..repositories.tenant_repository import TenantRepository
from ..schemas.user_schema import (
    UserCreate,
    UserPaginatedResponse,
    UserResponse,
    UserUpdate,
    User
)
from ...utils.utils import generate_activation_token, generate_uuid

logger = logging.getLogger(__name__)


class UserService:

    def create_system_user(self, data: UserCreate) -> UserResponse:
        """
        Create a system user (is_system_user=True).

        Args:
            data: Validated schema with user name and email.

        Returns:
            UserResponse with the created user.

        Raises:
            UserAlreadyExistsException: If a user with that email already exists.
            UserCreationException: If the database write fails.
        """
        session: Session = SessionLocal()
        user_repo = UserRepository(session)

        try:
            if user_repo.get_by_email(str(data.email)):
                raise UserAlreadyExistsException(
                    f"Usuario con email {data.email} ya existe"
                )

            try:
                user = user_repo.create(
                    {
                        "uuid": generate_uuid(),
                        "name": data.name,
                        "email": str(data.email),
                        "status": "pending",
                        "is_system_user": True,
                        "activation_token": generate_activation_token(
                            str(data.email), data.name
                        ),
                        "auth_provider": None,
                        "auth_provider_user_id": None,
                        "last_login": None,
                    }
                )
                session.commit()
                return UserResponse.model_validate(user)
            except Exception as e:
                session.rollback()
                raise UserCreationException(str(e)) from e
        finally:
            session.close()

    def get_by_id(
        self, user_id: int, tenant_id: int | None = None
    ) -> UserResponse:
        session: Session = SessionLocal()
        try:
            user_repo = UserRepository(session)
            user = user_repo.get_by_id(user_id)
            if not user:
                raise UserNotFoundException(f"Usuario {user_id} no encontrado")

            if tenant_id is not None:
                tenant_ids = {t.id for t in user.tenants}
                if tenant_id not in tenant_ids:
                    raise ForbiddenResourceException(
                        "No autorizado para acceder a este usuario"
                    )

            return UserResponse.model_validate(user)
        finally:
            session.close()

    def get_all(self, page: int, page_size: int, tenant_uuid: str | None = None ) -> UserPaginatedResponse:
        session: Session = SessionLocal()
        try:
            tenant = TenantRepository(session).get_by_uuid(tenant_uuid) if tenant_uuid else None
            tenant_id = tenant.id if tenant else None
            user_repo = UserRepository(session)
            users, total_rows = user_repo.get_all(page, page_size, tenant_id)
            total_pages = ceil(total_rows / page_size) if total_rows > 0 else 0
            return UserPaginatedResponse(
                rows=[UserResponse.model_validate(u) for u in users],
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                total_rows=total_rows,
            )
        finally:
            session.close()

    def update(
        self,
        user_id: int,
        data: UserUpdate,
        tenant_id: int | None = None,
    ) -> UserResponse:
        """
        Update non-null user fields.

        Args:
            user_id: Identifier of the user to update.
            data: Schema with fields to modify.
            tenant_id: If provided, verify that the user belongs to that tenant.

        Returns:
            UserResponse with the updated user.

        Raises:
            UserNotFoundException: If the user does not exist.
            ForbiddenResourceException: If the user does not belong to the provided tenant.
            UserAlreadyExistsException: If the new email already belongs to another user.
        """
        session: Session = SessionLocal()
        user_repo = UserRepository(session)
        try:
            user = user_repo.get_by_id(user_id)
            if not user:
                raise UserNotFoundException(f"Usuario {user_id} no encontrado")

            if tenant_id is not None:
                tenant_ids = {t.id for t in user.tenants}
                if tenant_id not in tenant_ids:
                    raise ForbiddenResourceException(
                        "No autorizado para acceder a este usuario"
                    )

            if data.email is not None and str(data.email) != user.email:
                if user_repo.get_by_email(str(data.email)):
                    raise UserAlreadyExistsException(
                        f"Usuario con email {data.email} ya existe"
                    )

            update_data = {
                k: v for k, v in data.model_dump().items() if v is not None
            }
            user_repo.update(user, update_data)
            session.commit()
            return UserResponse.model_validate(user)
        except (
            UserNotFoundException,
            ForbiddenResourceException,
            UserAlreadyExistsException,
        ):
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def search(
        self,
        search_text: str,
        page: int,
        page_size: int,
        tenant_uuid: str | None = None,
    ) -> UserPaginatedResponse:
        session: Session = SessionLocal()
        try:
            tenant = TenantRepository(session).get_by_uuid(tenant_uuid) if tenant_uuid else None
            tenant_id = tenant.id if tenant else None
            user_repo = UserRepository(session)
            users, total_rows = user_repo.get_by_filters(
                search_text, page, page_size, tenant_id
            )
            total_pages = ceil(total_rows / page_size) if total_rows > 0 else 0
            return UserPaginatedResponse(
                rows=[UserResponse.model_validate(u) for u in users],
                page=page,
                page_size=page_size,
                total_pages=total_pages,
                total_rows=total_rows,
            )
        finally:
            session.close()
    
    def auth_user(self, id:int) -> User:
        session: Session = SessionLocal()
        try:
            user_repo = UserRepository(session)
            user = user_repo.auth_user(id)
            print(user)
            auth =User.model_validate(
                user_id=user.id,
                tenant_id=user.tenants[0].id if user.tenants else None,
                role_id=user.roles[0].id if user.roles else None
            )
            if not user:
                raise UserNotFoundException(f"Usuario {id} no encontrado")
            return auth
        finally:
            session.close()
    