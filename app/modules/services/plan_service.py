import logging
from uuid import uuid4

from sqlalchemy.orm import Session

from ..exceptions.plan_exceptions import (
    InvalidLimitKeyException,
    InvalidLimitPeriodException,
    PlanInactiveException,
    PlanNameAlreadyExistsException,
    PlanNotFoundException,
)
from ..models.db import SessionLocal
from ..models.enums import LimitPeriod, PlanStatus, ResourceKey
from ..repositories.plan_limit_repository import PlanLimitRepository
from ..repositories.plan_repository import PlanRepository
from ..schemas.plan_schemas import (
    AssignPlanLimitsRequest,
    PlanCreateRequest,
    PlanResponse,
    PlanUpdateRequest,
)

logger = logging.getLogger(__name__)


class PlanService:
    def get_plan(self, plan_uuid: str) -> PlanResponse:
        """
        Return a plan by UUID with its limits.

        Args:
            plan_uuid: Public identifier of the plan.

        Returns:
            PlanResponse with the plan and its limits.

        Raises:
            PlanNotFoundException: If the plan does not exist.
        """
        session: Session = SessionLocal()
        try:
            plan_repo = PlanRepository(session)
            plan = plan_repo.get_by_uuid(plan_uuid)
            if not plan:
                raise PlanNotFoundException(f"Plan '{plan_uuid}' no encontrado")
            return PlanResponse.model_validate(plan)
        finally:
            session.close()

    def list_plans(self, include_all: bool = False) -> list[PlanResponse]:
        """
        List all plans. By default, only active plans are returned.

        Args:
            include_all: If True, return all plans without status filtering.

        Returns:
            List of PlanResponse.
        """
        session: Session = SessionLocal()
        try:
            plan_repo = PlanRepository(session)
            plans = plan_repo.get_all(include_all=include_all)
            return [PlanResponse.model_validate(p) for p in plans]
        finally:
            session.close()

    def search_plans(self, q: str, include_all: bool = False) -> list[PlanResponse]:
        """
        Search plans by partial match on name and description.

        Args:
            q: Search text.
            include_all: If True, include inactive plans.

        Returns:
            List of PlanResponse.
        """
        session: Session = SessionLocal()
        try:
            plan_repo = PlanRepository(session)
            plans = plan_repo.search(q=q, include_all=include_all)
            return [PlanResponse.model_validate(p) for p in plans]
        finally:
            session.close()

    def create_plan(self, data: PlanCreateRequest) -> PlanResponse:
        """
        Create a new plan.

        Args:
            data: Validated schema with plan data.

        Returns:
            PlanResponse with the created plan.

        Raises:
            PlanNameAlreadyExistsException: If a plan with that name already exists.
        """
        session: Session = SessionLocal()
        plan_repo = PlanRepository(session)
        try:
            if plan_repo.get_by_name(data.name):
                raise PlanNameAlreadyExistsException(f"Plan '{data.name}' ya existe")
            plan_data = {
                "uuid": str(uuid4()),
                "name": data.name,
                "description": data.description,
                "price": data.price,
                "currency": data.currency,
                "billing_cycle": data.billing_cycle.value,
                "tier": data.tier.value,
                "status": PlanStatus.ACTIVE.value,
            }
            plan = plan_repo.create(plan_data)
            session.commit()
            return PlanResponse.model_validate(plan)
        except PlanNameAlreadyExistsException:
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def update_plan(self, plan_uuid: str, data: PlanUpdateRequest) -> PlanResponse:
        """
        Update fields present in the request. Ignore fields set to None.

        Args:
            plan_uuid: UUID of the plan to update.
            data: Schema with fields to update.

        Returns:
            PlanResponse with the updated plan.

        Raises:
            PlanNotFoundException: If the plan does not exist.
            PlanInactiveException: If the plan is inactive.
            PlanNameAlreadyExistsException: If the new name is already used by another plan.
        """
        session: Session = SessionLocal()
        plan_repo = PlanRepository(session)
        try:
            plan = plan_repo.get_by_uuid(plan_uuid)
            if not plan:
                raise PlanNotFoundException(f"Plan '{plan_uuid}' no encontrado")
            if plan.status == PlanStatus.INACTIVE.value:
                raise PlanInactiveException(f"Plan '{plan_uuid}' está inactivo y no puede modificarse")
            if data.name is not None:
                existing = plan_repo.get_by_name(data.name)
                if existing and existing.id != plan.id:
                    raise PlanNameAlreadyExistsException(f"Ya existe un plan con el nombre '{data.name}'")
            update_data = data.model_dump(exclude_unset=True)
            plan_repo.update(plan, update_data)
            session.commit()
            return PlanResponse.model_validate(plan)
        except (PlanNotFoundException, PlanInactiveException, PlanNameAlreadyExistsException):
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def delete_plan(self, plan_uuid: str) -> PlanResponse:
        """
        Soft delete: mark the plan as INACTIVE.

        Args:
            plan_uuid: Plan UUID.

        Returns:
            PlanResponse with status updated to inactive.

        Raises:
            PlanNotFoundException: If the plan does not exist.
            PlanInactiveException: If the plan is already inactive.
        """
        session: Session = SessionLocal()
        plan_repo = PlanRepository(session)
        try:
            plan = plan_repo.get_by_uuid(plan_uuid)
            if not plan:
                raise PlanNotFoundException(f"Plan '{plan_uuid}' no encontrado")
            if plan.status == PlanStatus.INACTIVE.value:
                raise PlanInactiveException(f"Plan '{plan_uuid}' ya está inactivo")
            plan_repo.soft_delete(plan)
            session.commit()
            return PlanResponse.model_validate(plan)
        except (PlanNotFoundException, PlanInactiveException):
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def assign_limits(self, data: AssignPlanLimitsRequest) -> PlanResponse:
        """
        Assign or update limits for a plan. Deduplicate by limit_key (last one wins).

        Args:
            data: Schema with plan_uuid and a list of limits.

        Returns:
            PlanResponse with the updated limits list.

        Raises:
            PlanNotFoundException: If the plan does not exist.
            PlanInactiveException: If the plan is inactive.
            InvalidLimitKeyException: If any limit_key is invalid.
            InvalidLimitPeriodException: If any limit_period is invalid.
        """
        session: Session = SessionLocal()
        plan_repo = PlanRepository(session)
        limit_repo = PlanLimitRepository(session)
        try:
            plan = plan_repo.get_by_uuid(data.plan_uuid)
            if not plan:
                raise PlanNotFoundException(f"Plan '{data.plan_uuid}' no encontrado")
            if plan.status == PlanStatus.INACTIVE.value:
                raise PlanInactiveException(f"Plan '{data.plan_uuid}' está inactivo y no puede modificarse")

            valid_keys = {e.value for e in ResourceKey}
            valid_periods = {e.value for e in LimitPeriod}

            deduped: dict[str, dict] = {}
            for item in data.limits:
                key = item.limit_key.value
                period = item.limit_period.value
                if key not in valid_keys:
                    raise InvalidLimitKeyException(f"limit_key '{key}' no es válido")
                if period not in valid_periods:
                    raise InvalidLimitPeriodException(f"limit_period '{period}' no es válido")
                deduped[key] = {"limit_key": key, "limit_value": item.limit_value, "period": period}

            limit_repo.upsert_limits(plan.id, list(deduped.values()))
            session.commit()

            session.expire(plan)
            updated_plan = plan_repo.get_by_uuid(data.plan_uuid)
            return PlanResponse.model_validate(updated_plan)
        except (PlanNotFoundException, PlanInactiveException, InvalidLimitKeyException, InvalidLimitPeriodException):
            raise
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
