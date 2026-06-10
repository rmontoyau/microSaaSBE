from datetime import datetime

import pytest

from app.modules.exceptions.user_exceptions import UserAlreadyExistsException, UserNotFoundException
from app.modules.schemas.user_schema import UserPaginatedResponse, UserResponse


def _user_response() -> UserResponse:
    return UserResponse(
        id=1,
        uuid="user-uuid",
        name="Test User",
        email="test@test.com",
        status="pending",
        is_system_user=True,
        activation_token="token123",
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )


def _empty_user_paginated() -> UserPaginatedResponse:
    return UserPaginatedResponse(rows=[], page=1, page_size=20, total_pages=0, total_rows=0)


def test_post_system_user_success(client, mocker):
    mocker.patch("app.api.v1.users.user_service.create_system_user", return_value=_user_response())

    response = client.post(
        "/api/v1/users/",
        json={"name": "Test User", "email": "test@test.com"},
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["message"] == "success"
    assert body["status"] == 201
    assert "data" in body


def test_post_system_user_missing_body(client):
    response = client.post("/api/v1/users/", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_post_system_user_email_exists(client, mocker):
    mocker.patch(
        "app.api.v1.users.user_service.create_system_user",
        side_effect=UserAlreadyExistsException("Email ya existe"),
    )

    response = client.post(
        "/api/v1/users/",
        json={"name": "Test", "email": "existing@test.com"},
    )

    assert response.status_code == 409
    assert response.get_json()["code"] == "USER_ALREADY_EXISTS"


def test_get_system_user_by_id_success(client, mocker):
    mocker.patch("app.api.v1.users.user_service.get_by_id", return_value=_user_response())

    response = client.get("/api/v1/users/1")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["id"] == 1


def test_get_system_user_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.users.user_service.get_by_id",
        side_effect=UserNotFoundException("Usuario no encontrado"),
    )

    response = client.get("/api/v1/users/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "USER_NOT_FOUND"


def test_search_system_users_missing_q(client):
    response = client.get("/api/v1/users/search")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_search_system_users_success(client, mocker):
    mocker.patch("app.api.v1.users.user_service.search", return_value=_empty_user_paginated())

    response = client.get("/api/v1/users/search?q=test")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert "data" in body


# ---------------------------------------------------------------------------
# Forbidden — @can checks
# ---------------------------------------------------------------------------

def test_post_create_system_user_forbidden(forbidden_client):
    response = forbidden_client.post(
        "/api/v1/users/",
        json={"name": "Test", "email": "test@test.com"},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_get_list_system_users_forbidden(forbidden_client):
    response = forbidden_client.get("/api/v1/users/")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_get_system_user_by_id_forbidden(forbidden_client):
    response = forbidden_client.get("/api/v1/users/1")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_patch_system_user_forbidden(forbidden_client):
    response = forbidden_client.patch(
        "/api/v1/users/1",
        json={"name": "Nuevo Nombre"},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"
