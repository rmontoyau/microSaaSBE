from datetime import datetime

from app.modules.exceptions.tenant_exceptions import (
    TenantAlreadyExistsException,
    TenantNotFoundException,
)
from app.modules.exceptions.user_exceptions import UserAlreadyExistsException, UserNotFoundException
from app.modules.schemas.tenant_schema import TenantPaginatedResponse, TenantResponse
from app.modules.schemas.user_schema import UserPaginatedResponse, UserResponse


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tenant_response() -> TenantResponse:
    return TenantResponse(
        id=1,
        uuid="tenant-uuid",
        name="Test Tenant",
        email="tenant@test.com",
        status="pending",
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )


def _tenant_paginated(rows=None) -> TenantPaginatedResponse:
    rows = rows or []
    return TenantPaginatedResponse(
        rows=rows,
        page=1,
        page_size=20,
        total_pages=1 if rows else 0,
        total_rows=len(rows),
    )


def _user_response() -> UserResponse:
    return UserResponse(
        id=1,
        uuid="user-uuid",
        name="Test User",
        email="user@test.com",
        status="active",
        is_system_user=False,
        activation_token=None,
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )


def _user_paginated(rows=None) -> UserPaginatedResponse:
    rows = rows or []
    return UserPaginatedResponse(rows=rows, page=1, page_size=20, total_pages=0, total_rows=len(rows))


# ---------------------------------------------------------------------------
# POST /api/v1/tenant/ — create_tenant (no @can, public)
# ---------------------------------------------------------------------------

def test_post_tenant_success(client, mocker):
    mocker.patch("app.api.v1.tenant.tenant_service.create", return_value=_tenant_response())

    response = client.post(
        "/api/v1/tenant/",
        json={
            "tenant": {"name": "Test Tenant", "email": "tenant@test.com"},
            "user": {"name": "Owner", "email": "owner@test.com"},
        },
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["message"] == "success"
    assert body["status"] == 201
    assert "data" in body


def test_post_tenant_missing_body(client):
    response = client.post("/api/v1/tenant/", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_post_tenant_validation_error(client):
    response = client.post(
        "/api/v1/tenant/",
        json={"tenant": {"name": "Only Name"}, "user": {}},
    )

    assert response.status_code == 400


def test_post_tenant_already_exists(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.create",
        side_effect=TenantAlreadyExistsException("Tenant ya existe"),
    )

    response = client.post(
        "/api/v1/tenant/",
        json={
            "tenant": {"name": "Test", "email": "test@test.com"},
            "user": {"name": "Owner", "email": "owner@test.com"},
        },
    )

    assert response.status_code == 409
    assert response.get_json()["code"] == "TENANT_ALREADY_EXISTS"


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/ — list_tenants (@can system_tenant.read)
# ---------------------------------------------------------------------------

def test_get_list_tenants_success(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.get_all",
        return_value=_tenant_paginated([_tenant_response()]),
    )

    response = client.get("/api/v1/tenant/")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["total_rows"] == 1
    assert len(body["data"]["rows"]) == 1


def test_get_list_tenants_empty(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.get_all",
        return_value=_tenant_paginated(),
    )

    response = client.get("/api/v1/tenant/")

    assert response.status_code == 200
    assert response.get_json()["data"]["rows"] == []


def test_get_list_tenants_passes_pagination_params(client, mocker):
    mock_get_all = mocker.patch(
        "app.api.v1.tenant.tenant_service.get_all",
        return_value=_tenant_paginated(),
    )

    client.get("/api/v1/tenant/?page=2&page_size=5")

    mock_get_all.assert_called_once_with(2, 5)


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/me — get_me (@can tenant.read)
# ---------------------------------------------------------------------------

def test_get_me_success(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.get_by_id",
        return_value=_tenant_response(),
    )

    response = client.get("/api/v1/tenant/me")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["id"] == 1


def test_get_me_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.get_by_id",
        side_effect=TenantNotFoundException("no encontrado"),
    )

    response = client.get("/api/v1/tenant/me")

    assert response.status_code == 404
    assert response.get_json()["code"] == "TENANT_NOT_FOUND"


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/users — list_tenant_users (@can tenant_users.read)
# ---------------------------------------------------------------------------

def test_get_tenant_users_success(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.user_service.get_all",
        return_value=_user_paginated([_user_response()]),
    )

    response = client.get("/api/v1/tenant/users")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["total_rows"] == 1


def test_get_tenant_users_empty(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.user_service.get_all",
        return_value=_user_paginated(),
    )

    response = client.get("/api/v1/tenant/users")

    assert response.status_code == 200
    assert response.get_json()["data"]["rows"] == []


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/users/search — search_tenant_users (@can tenant_users.read)
# ---------------------------------------------------------------------------

def test_get_tenant_users_search_missing_q(client):
    response = client.get("/api/v1/tenant/users/search")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_get_tenant_users_search_success(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.user_service.search",
        return_value=_user_paginated([_user_response()]),
    )

    response = client.get("/api/v1/tenant/users/search?q=test")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert "data" in body


# ---------------------------------------------------------------------------
# POST /api/v1/tenant/users — create_tenant_user (@can tenant_users.create)
# ---------------------------------------------------------------------------

def test_post_tenant_user_success(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.create_tenant_user",
        return_value=_user_response(),
    )

    response = client.post(
        "/api/v1/tenant/users",
        json={"name": "New User", "email": "new@test.com"},
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["message"] == "success"
    assert body["status"] == 201


def test_post_tenant_user_missing_body(client):
    response = client.post("/api/v1/tenant/users", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_post_tenant_user_already_exists(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.create_tenant_user",
        side_effect=UserAlreadyExistsException("ya existe"),
    )

    response = client.post(
        "/api/v1/tenant/users",
        json={"name": "User", "email": "dup@test.com"},
    )

    assert response.status_code == 409
    assert response.get_json()["code"] == "USER_ALREADY_EXISTS"


# ---------------------------------------------------------------------------
# GET /api/v1/tenant/users/<id> — get_tenant_user (@can tenant_users.read)
# ---------------------------------------------------------------------------

def test_get_tenant_user_by_id_success(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.user_service.get_by_id",
        return_value=_user_response(),
    )

    response = client.get("/api/v1/tenant/users/1")

    assert response.status_code == 200
    body = response.get_json()
    assert body["data"]["id"] == 1


def test_get_tenant_user_by_id_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.user_service.get_by_id",
        side_effect=UserNotFoundException("no encontrado"),
    )

    response = client.get("/api/v1/tenant/users/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "USER_NOT_FOUND"


# ---------------------------------------------------------------------------
# PATCH /api/v1/tenant/ — update_tenant (@can tenant.update)
# ---------------------------------------------------------------------------

def test_patch_tenant_success(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.update",
        return_value=_tenant_response(),
    )

    response = client.patch(
        "/api/v1/tenant/",
        json={"name": "Nuevo Nombre"},
    )

    assert response.status_code == 200
    assert response.get_json()["message"] == "success"


def test_patch_tenant_missing_body(client):
    response = client.patch("/api/v1/tenant/", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_patch_tenant_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.update",
        side_effect=TenantNotFoundException("no encontrado"),
    )

    response = client.patch("/api/v1/tenant/", json={"name": "X"})

    assert response.status_code == 404
    assert response.get_json()["code"] == "TENANT_NOT_FOUND"


# ---------------------------------------------------------------------------
# Forbidden — @can checks
# ---------------------------------------------------------------------------

def test_get_list_tenants_forbidden(forbidden_client):
    response = forbidden_client.get("/api/v1/tenant/")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_get_me_forbidden(forbidden_client):
    response = forbidden_client.get("/api/v1/tenant/me")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_get_tenant_users_forbidden(forbidden_client):
    response = forbidden_client.get("/api/v1/tenant/users")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_post_tenant_user_forbidden(forbidden_client):
    response = forbidden_client.post(
        "/api/v1/tenant/users",
        json={"name": "User", "email": "user@test.com"},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_patch_tenant_forbidden(forbidden_client):
    response = forbidden_client.patch(
        "/api/v1/tenant/",
        json={"name": "X"},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"
