import logging
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.db_models import PlanLimits

logger = logging.getLogger(__name__)


class PlanLimitRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_plan_id(self, plan_id: int) -> list[PlanLimits]:
        return list(
            self.session.execute(
                select(PlanLimits).where(PlanLimits.plan_id == plan_id)
            ).scalars().all()
        )

    def get_by_plan_and_key(self, plan_id: int, limit_key: str) -> PlanLimits | None:
        return self.session.execute(
            select(PlanLimits).where(
                PlanLimits.plan_id == plan_id,
                PlanLimits.limit_key == limit_key,
            )
        ).scalar_one_or_none()

    def upsert_limits(self, plan_id: int, limits: list[dict]) -> list[PlanLimits]:
        """
        Inserta o actualiza límites para un plan. No elimina los existentes no mencionados.

        Args:
            plan_id: ID del plan.
            limits: Lista de dicts con claves limit_key, limit_value, period.

        Returns:
            Lista completa de límites del plan tras el upsert.
        """
        for item in limits:
            existing = self.get_by_plan_and_key(plan_id, item["limit_key"])
            if existing:
                existing.limit_value = item["limit_value"]
                existing.period = item["period"]
                self.session.flush()
            else:
                new_limit = PlanLimits(
                    plan_id=plan_id,
                    limit_key=item["limit_key"],
                    limit_value=item["limit_value"],
                    period=item["period"],
                )
                self.session.add(new_limit)
                self.session.flush()

        return self.get_by_plan_id(plan_id)
