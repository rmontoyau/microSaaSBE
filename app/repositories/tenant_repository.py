import logging

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models.db_models import Tenant

logger = logging.getLogger(__name__)


class TenantRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, tenant_id: int) -> Tenant | None:
        return self.session.execute(
            select(Tenant).where(Tenant.id == tenant_id)
        ).scalar_one_or_none()

    def get_by_uuid(self, uuid: str) -> Tenant | None:
        return self.session.execute(
            select(Tenant).where(Tenant.uuid == uuid)
        ).scalar_one_or_none()

    def get_by_email(self, email: str) -> Tenant | None:
        return self.session.execute(
            select(Tenant).where(Tenant.email == email)
        ).scalar_one_or_none()

    def get_by_name(self, name: str) -> Tenant | None:
        return self.session.execute(
            select(Tenant).where(Tenant.name == name)
        ).scalar_one_or_none()

    def get_all(self, page: int, page_size: int) -> tuple[list[Tenant], int]:
        offset = (page - 1) * page_size
        total: int = self.session.execute(
            select(func.count()).select_from(Tenant)
        ).scalar()
        tenants = self.session.execute(
            select(Tenant).offset(offset).limit(page_size)
        ).scalars().all()
        return list(tenants), total

    def create(self, data: dict) -> Tenant:
        tenant = Tenant(**data)
        self.session.add(tenant)
        self.session.flush()
        return tenant

    def update(self, tenant: Tenant, data: dict) -> Tenant:
        for key, value in data.items():
            setattr(tenant, key, value)
        self.session.flush()
        return tenant

    def get_by_filters(
        self, search_text: str, page: int, page_size: int
    ) -> tuple[list[Tenant], int]:
        offset = (page - 1) * page_size
        condition = or_(
            Tenant.name.ilike(f"%{search_text}%"),
            Tenant.email.ilike(f"%{search_text}%"),
        )
        total: int = self.session.execute(
            select(func.count()).select_from(Tenant).where(condition)
        ).scalar()
        tenants = self.session.execute(
            select(Tenant).where(condition).offset(offset).limit(page_size)
        ).scalars().all()
        return list(tenants), total

