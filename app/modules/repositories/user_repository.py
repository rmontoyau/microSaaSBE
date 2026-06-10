import logging

from sqlalchemy import func, insert, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.models import db

from ..models.db_models import User, tenant_users, Role, Permission,role_permissions

logger = logging.getLogger(__name__)


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, user_id: int) -> User | None:
        return self.session.execute(
            select(User)
            .options(joinedload(User.tenants))
            .where(User.id == user_id)
        ).scalar_one_or_none()
    

    def auth_user(self, user_id: int) -> User | None:
        user = (
           self.session.query(User)
            .options(
                joinedload(User.role).joinedload(Role.permissions),
                joinedload(User.tenants),
            )
            .filter(User.id == user_id)
            .first()
        )
        return user


    def get_by_uuid(self, uuid: str) -> User | None:
        return self.session.execute(
            select(User)
            .options(joinedload(User.tenants))
            .where(User.uuid == uuid)
        ).scalar_one_or_none()

    def get_by_email(self, email: str) -> User | None:
        return self.session.execute(
            select(User).where(User.email == email)
        ).scalar_one_or_none()

    def get_all(
        self, page: int, page_size: int, tenant_id: int | None = None
    ) -> tuple[list[User], int]:
        offset = (page - 1) * page_size
        base_query = select(User)
        count_query = select(func.count()).select_from(User)

        if tenant_id is not None:
            base_query = base_query.join(
                tenant_users, User.id == tenant_users.c.user_id
            ).where(tenant_users.c.tenant_id == tenant_id)
            count_query = count_query.join(
                tenant_users, User.id == tenant_users.c.user_id
            ).where(tenant_users.c.tenant_id == tenant_id)

        total: int = self.session.execute(count_query).scalar()
        users = self.session.execute(
            base_query.offset(offset).limit(page_size)
        ).scalars().all()
        return list(users), total

    def create(self, data: dict) -> User:
        user = User(**data)
        self.session.add(user)
        self.session.flush()
        return user

    def update(self, user: User, data: dict) -> User:
        for key, value in data.items():
            setattr(user, key, value)
        self.session.flush()
        return user

    def get_by_filters(
        self,
        search_text: str,
        page: int,
        page_size: int,
        tenant_id: int | None = None,
    ) -> tuple[list[User], int]:
        offset = (page - 1) * page_size
        condition = or_(
            User.name.ilike(f"%{search_text}%"),
            User.email.ilike(f"%{search_text}%"),
        )
        base_query = select(User).where(condition)
        count_query = select(func.count()).select_from(User).where(condition)

        if tenant_id is not None:
            base_query = base_query.join(
                tenant_users, User.id == tenant_users.c.user_id
            ).where(tenant_users.c.tenant_id == tenant_id)
            count_query = count_query.join(
                tenant_users, User.id == tenant_users.c.user_id
            ).where(tenant_users.c.tenant_id == tenant_id)

        total: int = self.session.execute(count_query).scalar()
        users = self.session.execute(
            base_query.offset(offset).limit(page_size)
        ).scalars().all()
        return list(users), total

    def add_user_to_tenant(self, user_id: int, tenant_id: int) -> None:
        self.session.execute(
            insert(tenant_users).values(user_id=user_id, tenant_id=tenant_id)
        )
        self.session.flush()
