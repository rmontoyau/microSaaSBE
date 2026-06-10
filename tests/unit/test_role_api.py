from datetime import datetime

import pytest

from app.modules.exceptions.role_exceptions import (
    RoleAlreadyExistsException,
    RoleNotFoundException,
)
from app.modules.schemas.role_schema import RolePaginatedResponse, RoleResponse


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _role_response() -> RoleResponse:
    return RoleResponse(
        id=1,
        name="admin",
        display_name="admin",
        description=None,
        permissions=[],
    )


def _role_paginated(rows=None) -> RolePaginatedResponse:
    rows = rows or []
    return RolePaginatedResponse(
        rows=rows,
        page=1,
        page_size=20,
        total_pages=1 if rows else 0,
        total_rows=len(rows),
    )


# ---------------------------------------------------------------------------
# POST /api/v1/roles/
# ---------------------------------------------------------------------------

def test_post_create_role_success(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.create",
        return_value=_role_response(),
    )

    response = client.post("/api/v1/roles/", json={"display_name": "admin", "description": None})

    assert response.status_code == 201
    body = response.get_json()
    assert body["message"] == "success"
    assert body["status"] == 201
    assert body["data"]["name"] == "admin"


def test_post_create_role_missing_body(client):
    response = client.post("/api/v1/roles/", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_post_create_role_already_exists(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.create",
        side_effect=RoleAlreadyExistsException("ya existe"),
    )

    response = client.post("/api/v1/roles/", json={"display_name": "admin", "description": None})

    assert response.status_code == 409
    assert response.get_json()["code"] == "ROLE_ALREADY_EXISTS"


def test_post_create_role_validation_error(client):
    response = client.post("/api/v1/roles/", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "VALIDATION_ERROR"


# ---------------------------------------------------------------------------
# GET /api/v1/roles/
# ---------------------------------------------------------------------------

def test_get_list_roles_success(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.get_all",
        return_value=_role_paginated([_role_response()]),
    )

    response = client.get("/api/v1/roles/")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["total_rows"] == 1
    assert len(body["data"]["rows"]) == 1


def test_get_list_roles_empty(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.get_all",
        return_value=_role_paginated(),
    )

    response = client.get("/api/v1/roles/")

    assert response.status_code == 200
    assert response.get_json()["data"]["rows"] == []


def test_get_list_roles_passes_pagination_params(client, mocker):
    mock_get_all = mocker.patch(
        "app.api.v1.role.role_service.get_all",
        return_value=_role_paginated(),
    )

    client.get("/api/v1/roles/?page=3&page_size=10")

    mock_get_all.assert_called_once_with(3, 10)


# ---------------------------------------------------------------------------
# GET /api/v1/roles/<role_id>
# ---------------------------------------------------------------------------

def test_get_role_by_id_success(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.get_by_id",
        return_value=_role_response(),
    )

    response = client.get("/api/v1/roles/1")

    assert response.status_code == 200
    body = response.get_json()
    assert body["data"]["id"] == 1
    assert body["data"]["name"] == "admin"


def test_get_role_by_id_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.get_by_id",
        side_effect=RoleNotFoundException("no encontrado"),
    )

    response = client.get("/api/v1/roles/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "ROLE_NOT_FOUND"


# ---------------------------------------------------------------------------
# PUT /api/v1/roles/<role_id>
# ---------------------------------------------------------------------------

def test_put_update_role_success(client, mocker):
    updated = _role_response()
    updated.name = "editor"
    mocker.patch(
        "app.api.v1.role.role_service.update",
        return_value=updated,
    )

    response = client.put("/api/v1/roles/1", json={"display_name": "editor", "description": None})

    assert response.status_code == 200
    assert response.get_json()["message"] == "success"


def test_put_update_role_missing_body(client):
    response = client.put("/api/v1/roles/1", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_put_update_role_validation_error(client):
    response = client.put("/api/v1/roles/1", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "VALIDATION_ERROR"


def test_put_update_role_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.update",
        side_effect=RoleNotFoundException("no encontrado"),
    )

    response = client.put("/api/v1/roles/999", json={"display_name": "editor", "description": None})

    assert response.status_code == 404
    assert response.get_json()["code"] == "ROLE_NOT_FOUND"


def test_put_update_role_name_conflict(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.update",
        side_effect=RoleAlreadyExistsException("ya existe"),
    )

    response = client.put("/api/v1/roles/1", json={"display_name": "editor", "description": None})

    assert response.status_code == 409
    assert response.get_json()["code"] == "ROLE_ALREADY_EXISTS"


# ---------------------------------------------------------------------------
# DELETE /api/v1/roles/<role_id>
# ---------------------------------------------------------------------------

def test_delete_role_success(client, mocker):
    mocker.patch("app.api.v1.role.role_service.delete", return_value=None)

    response = client.delete("/api/v1/roles/1")

    assert response.status_code == 204
    assert response.data == b""


def test_delete_role_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.delete",
        side_effect=RoleNotFoundException("no encontrado"),
    )

    response = client.delete("/api/v1/roles/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "ROLE_NOT_FOUND"


# ---------------------------------------------------------------------------
# POST /api/v1/roles/permissions
# ---------------------------------------------------------------------------

def test_post_assign_permissions_success(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.assign_permissions",
        return_value=_role_response(),
    )

    response = client.post(
        "/api/v1/roles/permissions",
        json={
            "role": "admin",
            "permissions": ["users.read", "users.create"],
        },
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["name"] == "admin"


def test_post_assign_permissions_missing_body(client):
    response = client.post(
        "/api/v1/roles/permissions",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_post_assign_permissions_validation_error(client):
    response = client.post("/api/v1/roles/permissions", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "VALIDATION_ERROR"


def test_post_assign_permissions_role_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.assign_permissions",
        side_effect=RoleNotFoundException("no encontrado"),
    )

    response = client.post(
        "/api/v1/roles/permissions",
        json={"role": "ghost", "permissions": []},
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "ROLE_NOT_FOUND"


def test_post_assign_permissions_empty_list(client, mocker):
    mocker.patch(
        "app.api.v1.role.role_service.assign_permissions",
        return_value=_role_response(),
    )

    response = client.post(
        "/api/v1/roles/permissions",
        json={"role": "admin", "permissions": []},
    )

    assert response.status_code == 200


# ---------------------------------------------------------------------------
# Forbidden — @can checks
# ---------------------------------------------------------------------------

def test_post_create_role_forbidden(forbidden_client):
    response = forbidden_client.post(
        "/api/v1/roles/",
        json={"display_name": "admin", "description": None},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_get_list_roles_forbidden(forbidden_client):
    response = forbidden_client.get("/api/v1/roles/")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_put_update_role_forbidden(forbidden_client):
    response = forbidden_client.put(
        "/api/v1/roles/1",
        json={"display_name": "editor", "description": None},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_delete_role_forbidden(forbidden_client):
    response = forbidden_client.delete("/api/v1/roles/1")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_post_assign_permissions_forbidden(forbidden_client):
    response = forbidden_client.post(
        "/api/v1/roles/permissions",
        json={"role": "admin", "permissions": ["users.read"]},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"
