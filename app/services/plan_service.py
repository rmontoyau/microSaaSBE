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
        Retorna un plan por uuid con sus límites.

        Args:
            plan_uuid: Identificador público del plan.

        Returns:
            PlanResponse con el plan y sus límites.

        Raises:
            PlanNotFoundException: Si no existe el plan.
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
        Lista todos los planes. Por defecto solo los activos.

        Args:
            include_all: Si True, retorna todos los planes sin filtro de status.

        Returns:
            Lista de PlanResponse.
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
        Busca planes por coincidencia parcial en nombre y descripción.

        Args:
            q: Texto de búsqueda.
            include_all: Si True, incluye planes inactivos.

        Returns:
            Lista de PlanResponse.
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
        Crea un nuevo plan.

        Args:
            data: Schema validado con los datos del plan.

        Returns:
            PlanResponse con el plan creado.

        Raises:
            PlanNameAlreadyExistsException: Si ya existe un plan con ese nombre.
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
        Actualiza los campos presentes en el request. Ignora los campos None.

        Args:
            plan_uuid: UUID del plan a actualizar.
            data: Schema con los campos a actualizar.

        Returns:
            PlanResponse con el plan actualizado.

        Raises:
            PlanNotFoundException: Si no existe el plan.
            PlanInactiveException: Si el plan está inactivo.
            PlanNameAlreadyExistsException: Si el nuevo nombre ya está en uso por otro plan.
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
        Soft delete: marca el plan como INACTIVE.

        Args:
            plan_uuid: UUID del plan.

        Returns:
            PlanResponse con status actualizado a inactive.

        Raises:
            PlanNotFoundException: Si no existe el plan.
            PlanInactiveException: Si el plan ya está inactivo.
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
        Asigna o actualiza límites a un plan. Deduplica por limit_key (último gana).

        Args:
            data: Schema con plan_uuid y lista de límites.

        Returns:
            PlanResponse con la lista de límites actualizada.

        Raises:
            PlanNotFoundException: Si no existe el plan.
            PlanInactiveException: Si el plan está inactivo.
            InvalidLimitKeyException: Si algún limit_key no es válido.
            InvalidLimitPeriodException: Si algún limit_period no es válido.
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
