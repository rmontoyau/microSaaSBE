from datetime import datetime

import pytest

from app.exceptions.tenant_exceptions import (
    TenantAlreadyExistsException,
    TenantNotFoundException,
)
from app.schemas.tenant_schema import TenantPaginatedResponse, TenantResponse
from app.schemas.user_schema import UserPaginatedResponse


def _tenant_response() -> TenantResponse:
    return TenantResponse(
        id=1,
        uuid="tenant-uuid",
        name="Test Tenant",
        email="tenant@test.com",
        status=0,
        is_individual=True,
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )


def _empty_user_paginated() -> UserPaginatedResponse:
    return UserPaginatedResponse(rows=[], page=1, page_size=20, total_pages=0, total_rows=0)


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


def test_get_tenant_by_id_success(client, mocker):
    mocker.patch("app.api.v1.tenant.tenant_service.get_by_id", return_value=_tenant_response())

    response = client.get("/api/v1/tenant/1")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["id"] == 1


def test_get_tenant_by_id_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.tenant.tenant_service.get_by_id",
        side_effect=TenantNotFoundException("Tenant no encontrado"),
    )

    response = client.get("/api/v1/tenant/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "TENANT_NOT_FOUND"


def test_get_tenant_users_missing_header(client):
    response = client.get("/api/v1/tenant/users")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_get_tenant_users_search_missing_q(client):
    response = client.get("/api/v1/tenant/users/search", headers={"tenant_id": "1"})

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_get_tenant_users_search_success(client, mocker):
    mocker.patch("app.api.v1.tenant.user_service.search", return_value=_empty_user_paginated())

    response = client.get(
        "/api/v1/tenant/users/search?q=test",
        headers={"tenant_id": "1"},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert "data" in body
