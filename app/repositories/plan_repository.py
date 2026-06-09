import logging
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ..models.db_models import Plan
from ..models.enums import PlanStatus

logger = logging.getLogger(__name__)


class PlanRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, plan_id: int) -> Plan | None:
        return self.session.execute(
            select(Plan)
            .options(selectinload(Plan.limits))
            .where(Plan.id == plan_id)
        ).scalar_one_or_none()

    def get_by_uuid(self, plan_uuid: str) -> Plan | None:
        return self.session.execute(
            select(Plan)
            .options(selectinload(Plan.limits))
            .where(Plan.uuid == plan_uuid)
        ).scalar_one_or_none()

    def get_by_name(self, name: str) -> Plan | None:
        return self.session.execute(
            select(Plan)
            .options(selectinload(Plan.limits))
            .where(Plan.name == name)
        ).scalar_one_or_none()

    def get_all(self, include_all: bool = False) -> list[Plan]:
        query = select(Plan).options(selectinload(Plan.limits))
        if not include_all:
            query = query.where(Plan.status == PlanStatus.ACTIVE.value)
        return list(self.session.execute(query).scalars().all())

    def search(self, q: str, include_all: bool = False) -> list[Plan]:
        condition = or_(
            Plan.name.ilike(f"%{q}%"),
            Plan.description.ilike(f"%{q}%"),
        )
        query = select(Plan).options(selectinload(Plan.limits)).where(condition)
        if not include_all:
            query = query.where(Plan.status == PlanStatus.ACTIVE.value)
        return list(self.session.execute(query).scalars().all())

    def create(self, data: dict) -> Plan:
        plan = Plan(**data)
        self.session.add(plan)
        self.session.flush()
        return plan

    def update(self, plan: Plan, data: dict) -> Plan:
        for field, value in data.items():
            setattr(plan, field, value)
        self.session.flush()
        return plan

    def soft_delete(self, plan: Plan) -> Plan:
        plan.status = PlanStatus.INACTIVE.value
        self.session.flush()
        return plan
