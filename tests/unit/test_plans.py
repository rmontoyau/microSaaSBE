from datetime import datetime

import pytest

from app.modules.exceptions.plan_exceptions import (
    InvalidLimitKeyException,
    InvalidLimitPeriodException,
    PlanInactiveException,
    PlanNameAlreadyExistsException,
    PlanNotFoundException,
)
from app.modules.models.enums import BillingCycle, LimitPeriod, PlanStatus, PlanTier, ResourceKey
from app.modules.schemas.plan_schemas import (
    AssignPlanLimitsRequest,
    PlanCreateRequest,
    PlanLimitItemSchema,
    PlanLimitResponse,
    PlanResponse,
    PlanUpdateRequest,
)
from app.modules.services.plan_service import PlanService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _limit_response(
    limit_key: str = "users",
    limit_value: int = 100,
    limit_period: str = "monthly",
) -> PlanLimitResponse:
    return PlanLimitResponse(
        limit_key=limit_key,
        limit_value=limit_value,
        period=limit_period,
    )


def _plan_response(
    uuid: str = "test-uuid-1234",
    name: str = "Basic",
    status: str = PlanStatus.ACTIVE.value,
    limits: list[PlanLimitResponse] | None = None,
) -> PlanResponse:
    return PlanResponse(
        uuid=uuid,
        name=name,
        description="A basic plan",
        price=9.99,
        currency="USD",
        billing_cycle=BillingCycle.MONTHLY.value,
        tier=PlanTier.BASIC.value,
        status=status,
        limits=limits or [],
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )


def _patch_service(mocker):
    mock_session = mocker.MagicMock()
    mocker.patch("app.modules.services.plan_service.SessionLocal", return_value=mock_session)
    mock_plan_repo = mocker.MagicMock()
    mock_limit_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.plan_service.PlanRepository", return_value=mock_plan_repo)
    mocker.patch("app.modules.services.plan_service.PlanLimitRepository", return_value=mock_limit_repo)
    return mock_session, mock_plan_repo, mock_limit_repo


def _mock_plan_orm(mocker, status: str = PlanStatus.ACTIVE.value):
    m = mocker.MagicMock()
    m.id = 1
    m.uuid = "test-uuid-1234"
    m.name = "Basic"
    m.description = "A basic plan"
    m.price = 9.99
    m.currency = "USD"
    m.billing_cycle = BillingCycle.MONTHLY.value
    m.status = status
    m.limits = []
    m.created_at = datetime(2024, 1, 1)
    m.updated_at = datetime(2024, 1, 1)
    return m


# ---------------------------------------------------------------------------
# Plans CRUD — API level
# ---------------------------------------------------------------------------

def test_create_plan_success(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.create_plan",
        return_value=_plan_response(),
    )
    response = client.post(
        "/api/v1/plans/",
        json={
            "name": "Basic",
            "price": 9.99,
            "currency": "USD",
            "billing_cycle": "monthly",
            "tier": "basic",
        },
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["message"] == "Plan created successfully"
    assert body["data"]["name"] == "Basic"
    assert body["data"]["price"] == 9.99


def test_create_plan_duplicate_name_returns_409(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.create_plan",
        side_effect=PlanNameAlreadyExistsException("ya existe"),
    )
    response = client.post(
        "/api/v1/plans/",
        json={"name": "Basic", "price": 9.99, "currency": "USD", "billing_cycle": "monthly", "tier": "basic"},
    )
    assert response.status_code == 409
    assert response.get_json()["code"] == "PLAN_NAME_ALREADY_EXISTS"


def test_get_plan_success(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.get_plan",
        return_value=_plan_response(),
    )
    response = client.get("/api/v1/plans/test-uuid-1234")
    assert response.status_code == 200
    body = response.get_json()
    assert body["data"]["uuid"] == "test-uuid-1234"
    assert body["message"] == "Plan retrieved successfully"


def test_get_plan_not_found_returns_404(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.get_plan",
        side_effect=PlanNotFoundException("no encontrado"),
    )
    response = client.get("/api/v1/plans/nonexistent-uuid")
    assert response.status_code == 404
    assert response.get_json()["code"] == "PLAN_NOT_FOUND"


def test_list_plans_returns_only_active_by_default(client, mocker):
    active_plan = _plan_response(status=PlanStatus.ACTIVE.value)
    mock_list = mocker.patch(
        "app.api.v1.plans.plan_service.list_plans",
        return_value=[active_plan],
    )
    response = client.get("/api/v1/plans/")
    assert response.status_code == 200
    mock_list.assert_called_once_with(include_all=False)
    body = response.get_json()
    assert len(body["data"]) == 1
    assert body["data"][0]["status"] == PlanStatus.ACTIVE.value


def test_list_plans_include_all_returns_inactive(client, mocker):
    inactive_plan = _plan_response(status=PlanStatus.INACTIVE.value)
    mock_list = mocker.patch(
        "app.api.v1.plans.plan_service.list_plans",
        return_value=[inactive_plan],
    )
    response = client.get("/api/v1/plans/?include_all=true")
    assert response.status_code == 200
    mock_list.assert_called_once_with(include_all=True)
    body = response.get_json()
    assert body["data"][0]["status"] == PlanStatus.INACTIVE.value


def test_update_plan_success(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.update_plan",
        return_value=_plan_response(name="Pro"),
    )
    response = client.put(
        "/api/v1/plans/test-uuid-1234",
        json={"name": "Pro", "price": 19.99},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "Plan updated successfully"


def test_update_plan_not_found_returns_404(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.update_plan",
        side_effect=PlanNotFoundException("no encontrado"),
    )
    response = client.put("/api/v1/plans/ghost-uuid", json={"name": "X"})
    assert response.status_code == 404
    assert response.get_json()["code"] == "PLAN_NOT_FOUND"


def test_update_plan_inactive_returns_422(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.update_plan",
        side_effect=PlanInactiveException("inactivo"),
    )
    response = client.put("/api/v1/plans/test-uuid-1234", json={"name": "X"})
    assert response.status_code == 422
    assert response.get_json()["code"] == "PLAN_INACTIVE"


def test_delete_plan_success_sets_status_inactive(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.delete_plan",
        return_value=_plan_response(status=PlanStatus.INACTIVE.value),
    )
    response = client.delete("/api/v1/plans/test-uuid-1234")
    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "Plan deactivated successfully"
    assert body["data"]["status"] == PlanStatus.INACTIVE.value


def test_delete_plan_not_found_returns_404(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.delete_plan",
        side_effect=PlanNotFoundException("no encontrado"),
    )
    response = client.delete("/api/v1/plans/ghost-uuid")
    assert response.status_code == 404
    assert response.get_json()["code"] == "PLAN_NOT_FOUND"


def test_delete_already_inactive_plan_returns_422(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.delete_plan",
        side_effect=PlanInactiveException("ya inactivo"),
    )
    response = client.delete("/api/v1/plans/test-uuid-1234")
    assert response.status_code == 422
    assert response.get_json()["code"] == "PLAN_INACTIVE"


# ---------------------------------------------------------------------------
# Search — API level
# ---------------------------------------------------------------------------

def test_search_plans_by_name(client, mocker):
    matched = _plan_response(name="Enterprise")
    mock_search = mocker.patch(
        "app.api.v1.plans.plan_service.search_plans",
        return_value=[matched],
    )
    response = client.get("/api/v1/plans/search?q=Enterprise")
    assert response.status_code == 200
    mock_search.assert_called_once_with(q="Enterprise", include_all=False)
    assert response.get_json()["data"][0]["name"] == "Enterprise"


def test_search_plans_by_description(client, mocker):
    matched = _plan_response(name="Pro")
    mocker.patch(
        "app.api.v1.plans.plan_service.search_plans",
        return_value=[matched],
    )
    response = client.get("/api/v1/plans/search?q=basic+plan")
    assert response.status_code == 200
    assert len(response.get_json()["data"]) == 1


def test_search_plans_only_active_by_default(client, mocker):
    mock_search = mocker.patch(
        "app.api.v1.plans.plan_service.search_plans",
        return_value=[],
    )
    client.get("/api/v1/plans/search?q=plan")
    mock_search.assert_called_once_with(q="plan", include_all=False)


def test_search_plans_include_all(client, mocker):
    mock_search = mocker.patch(
        "app.api.v1.plans.plan_service.search_plans",
        return_value=[],
    )
    client.get("/api/v1/plans/search?q=plan&include_all=true")
    mock_search.assert_called_once_with(q="plan", include_all=True)


def test_search_plans_missing_q_returns_400(client):
    response = client.get("/api/v1/plans/search")
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# Plan Limits — API level
# ---------------------------------------------------------------------------

def test_assign_limits_creates_new_limits(client, mocker):
    plan_with_limits = _plan_response(
        limits=[_limit_response("users", 100, "monthly")]
    )
    mocker.patch(
        "app.api.v1.plans.plan_service.assign_limits",
        return_value=plan_with_limits,
    )
    response = client.post(
        "/api/v1/plans/limits",
        json={
            "plan_uuid": "test-uuid-1234",
            "limits": [{"limit_key": "users", "limit_value": 100, "limit_period": "monthly"}],
        },
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "Plan limits assigned successfully"
    assert body["data"]["limits"][0]["limit_key"] == "users"
    assert body["data"]["limits"][0]["limit_value"] == 100


def test_assign_limits_updates_existing_limit(client, mocker):
    updated = _plan_response(limits=[_limit_response("users", 500, "monthly")])
    mocker.patch(
        "app.api.v1.plans.plan_service.assign_limits",
        return_value=updated,
    )
    response = client.post(
        "/api/v1/plans/limits",
        json={
            "plan_uuid": "test-uuid-1234",
            "limits": [{"limit_key": "users", "limit_value": 500, "limit_period": "monthly"}],
        },
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["limits"][0]["limit_value"] == 500


def test_assign_limits_duplicate_key_uses_last_value(mocker):
    """Service-level test: verifies that when duplicate limit_keys arrive, the last wins."""
    mock_session, mock_plan_repo, mock_limit_repo = _patch_service(mocker)
    plan_orm = _mock_plan_orm(mocker)
    mock_plan_repo.get_by_uuid.return_value = plan_orm

    updated_limit = mocker.MagicMock()
    updated_limit.limit_key = "users"
    updated_limit.limit_value = 999
    updated_limit.period = "monthly"
    mock_limit_repo.upsert_limits.return_value = [updated_limit]

    mocker.patch(
        "app.modules.services.plan_service.PlanResponse.model_validate",
        return_value=_plan_response(limits=[_limit_response("users", 999, "monthly")]),
    )

    data = AssignPlanLimitsRequest(
        plan_uuid="test-uuid-1234",
        limits=[
            PlanLimitItemSchema(limit_key=ResourceKey.USERS, limit_value=100, limit_period=LimitPeriod.MONTHLY),
            PlanLimitItemSchema(limit_key=ResourceKey.USERS, limit_value=999, limit_period=LimitPeriod.MONTHLY),
        ],
    )

    result = PlanService().assign_limits(data)

    call_args = mock_limit_repo.upsert_limits.call_args
    limits_passed = call_args[0][1]
    assert len(limits_passed) == 1, "Duplicates should be collapsed to one entry"
    assert limits_passed[0]["limit_value"] == 999, "Last value should win"


def test_assign_limits_does_not_delete_existing_unmentioned_limits(client, mocker):
    existing_plus_new = _plan_response(
        limits=[
            _limit_response("users", 100, "monthly"),
            _limit_response("projects", 5, "forever"),
        ]
    )
    mocker.patch(
        "app.api.v1.plans.plan_service.assign_limits",
        return_value=existing_plus_new,
    )
    response = client.post(
        "/api/v1/plans/limits",
        json={
            "plan_uuid": "test-uuid-1234",
            "limits": [{"limit_key": "projects", "limit_value": 5, "limit_period": "forever"}],
        },
    )
    assert response.status_code == 200
    limits = response.get_json()["data"]["limits"]
    keys = [lim["limit_key"] for lim in limits]
    assert "users" in keys
    assert "projects" in keys


def test_assign_limits_inactive_plan_returns_422(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.assign_limits",
        side_effect=PlanInactiveException("inactivo"),
    )
    response = client.post(
        "/api/v1/plans/limits",
        json={
            "plan_uuid": "test-uuid-1234",
            "limits": [{"limit_key": "users", "limit_value": 100, "limit_period": "monthly"}],
        },
    )
    assert response.status_code == 422
    assert response.get_json()["code"] == "PLAN_INACTIVE"


def test_assign_limits_invalid_limit_key_returns_400(client):
    response = client.post(
        "/api/v1/plans/limits",
        json={
            "plan_uuid": "test-uuid-1234",
            "limits": [{"limit_key": "invalid_key", "limit_value": 100, "limit_period": "monthly"}],
        },
    )
    assert response.status_code == 400


def test_assign_limits_invalid_limit_period_returns_400(client):
    response = client.post(
        "/api/v1/plans/limits",
        json={
            "plan_uuid": "test-uuid-1234",
            "limits": [{"limit_key": "users", "limit_value": 100, "limit_period": "quarterly"}],
        },
    )
    assert response.status_code == 400


def test_assign_limits_plan_not_found_returns_404(client, mocker):
    mocker.patch(
        "app.api.v1.plans.plan_service.assign_limits",
        side_effect=PlanNotFoundException("no encontrado"),
    )
    response = client.post(
        "/api/v1/plans/limits",
        json={
            "plan_uuid": "ghost-uuid",
            "limits": [{"limit_key": "users", "limit_value": 100, "limit_period": "monthly"}],
        },
    )
    assert response.status_code == 404
    assert response.get_json()["code"] == "PLAN_NOT_FOUND"
