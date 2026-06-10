from datetime import datetime

import pytest

from app.modules.exceptions.module_exceptions import (
    ModuleAlreadyExistsException,
    ModuleNotFoundException,
)
from app.modules.schemas.module_schema import ModulePaginatedResponse, ModuleResponse


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _module_response() -> ModuleResponse:
    return ModuleResponse(
        id=1,
        name="gestion_usuarios",
        display_name="Gestión Usuarios",
        description=None,
        created_at=datetime(2024, 1, 1),
        updated_at=datetime(2024, 1, 1),
    )


def _module_paginated(rows=None) -> ModulePaginatedResponse:
    rows = rows or []
    return ModulePaginatedResponse(
        rows=rows,
        page=1,
        page_size=20,
        total_pages=1 if rows else 0,
        total_rows=len(rows),
    )


# ---------------------------------------------------------------------------
# POST /api/v1/modules/
# ---------------------------------------------------------------------------

def test_post_create_module_success(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.create",
        return_value=_module_response(),
    )

    response = client.post(
        "/api/v1/modules/",
        json={"display_name": "Gestión Usuarios", "description": None},
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["message"] == "success"
    assert body["status"] == 201
    assert body["data"]["name"] == "gestion_usuarios"


def test_post_create_module_missing_body(client):
    response = client.post("/api/v1/modules/", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_post_create_module_already_exists(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.create",
        side_effect=ModuleAlreadyExistsException("ya existe"),
    )

    response = client.post(
        "/api/v1/modules/",
        json={"display_name": "Gestión Usuarios", "description": None},
    )

    assert response.status_code == 409
    assert response.get_json()["code"] == "MODULE_ALREADY_EXISTS"


def test_post_create_module_validation_error(client):
    response = client.post("/api/v1/modules/", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "VALIDATION_ERROR"


# ---------------------------------------------------------------------------
# GET /api/v1/modules/
# ---------------------------------------------------------------------------

def test_get_list_modules_success(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.get_all",
        return_value=_module_paginated([_module_response()]),
    )

    response = client.get("/api/v1/modules/")

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"
    assert body["data"]["total_rows"] == 1
    assert len(body["data"]["rows"]) == 1


def test_get_list_modules_empty(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.get_all",
        return_value=_module_paginated(),
    )

    response = client.get("/api/v1/modules/")

    assert response.status_code == 200
    assert response.get_json()["data"]["rows"] == []


def test_get_list_modules_passes_pagination_params(client, mocker):
    mock_get_all = mocker.patch(
        "app.api.v1.module.module_service.get_all",
        return_value=_module_paginated(),
    )

    client.get("/api/v1/modules/?page=2&page_size=5")

    mock_get_all.assert_called_once_with(2, 5)


# ---------------------------------------------------------------------------
# GET /api/v1/modules/search
# ---------------------------------------------------------------------------

def test_get_search_modules_success(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.search",
        return_value=_module_paginated([_module_response()]),
    )

    response = client.get("/api/v1/modules/search?q=gestion")

    assert response.status_code == 200
    body = response.get_json()
    assert body["data"]["total_rows"] == 1


def test_get_search_modules_missing_q(client):
    response = client.get("/api/v1/modules/search")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_get_search_modules_empty_q(client):
    response = client.get("/api/v1/modules/search?q=")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_get_search_modules_no_results(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.search",
        return_value=_module_paginated(),
    )

    response = client.get("/api/v1/modules/search?q=nonexistent")

    assert response.status_code == 200
    assert response.get_json()["data"]["rows"] == []


# ---------------------------------------------------------------------------
# GET /api/v1/modules/<module_id>
# ---------------------------------------------------------------------------

def test_get_module_by_id_success(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.get_by_id",
        return_value=_module_response(),
    )

    response = client.get("/api/v1/modules/1")

    assert response.status_code == 200
    body = response.get_json()
    assert body["data"]["id"] == 1
    assert body["data"]["name"] == "gestion_usuarios"


def test_get_module_by_id_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.get_by_id",
        side_effect=ModuleNotFoundException("no encontrado"),
    )

    response = client.get("/api/v1/modules/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "MODULE_NOT_FOUND"


# ---------------------------------------------------------------------------
# PUT /api/v1/modules/<module_id>
# ---------------------------------------------------------------------------

def test_put_update_module_success(client, mocker):
    updated = _module_response()
    updated.display_name = "Nuevo Nombre"
    mocker.patch(
        "app.api.v1.module.module_service.update",
        return_value=updated,
    )

    response = client.put(
        "/api/v1/modules/1",
        json={"display_name": "Nuevo Nombre", "description": None},
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["message"] == "success"


def test_put_update_module_missing_body(client):
    response = client.put("/api/v1/modules/1", content_type="application/json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_BODY"


def test_put_update_module_validation_error(client):
    response = client.put("/api/v1/modules/1", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "VALIDATION_ERROR"


def test_put_update_module_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.update",
        side_effect=ModuleNotFoundException("no encontrado"),
    )

    response = client.put(
        "/api/v1/modules/999",
        json={"display_name": "X", "description": None},
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "MODULE_NOT_FOUND"


# ---------------------------------------------------------------------------
# DELETE /api/v1/modules/<module_id>
# ---------------------------------------------------------------------------

def test_delete_module_success(client, mocker):
    mocker.patch("app.api.v1.module.module_service.delete", return_value=None)

    response = client.delete("/api/v1/modules/1")

    assert response.status_code == 204
    assert response.data == b""


def test_delete_module_not_found(client, mocker):
    mocker.patch(
        "app.api.v1.module.module_service.delete",
        side_effect=ModuleNotFoundException("no encontrado"),
    )

    response = client.delete("/api/v1/modules/999")

    assert response.status_code == 404
    assert response.get_json()["code"] == "MODULE_NOT_FOUND"


# ---------------------------------------------------------------------------
# Forbidden — @can checks
# ---------------------------------------------------------------------------

def test_post_create_module_forbidden(forbidden_client):
    response = forbidden_client.post(
        "/api/v1/modules/",
        json={"display_name": "X", "description": None},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_get_list_modules_forbidden(forbidden_client):
    response = forbidden_client.get("/api/v1/modules/")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_put_update_module_forbidden(forbidden_client):
    response = forbidden_client.put(
        "/api/v1/modules/1",
        json={"display_name": "X", "description": None},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"


def test_delete_module_forbidden(forbidden_client):
    response = forbidden_client.delete("/api/v1/modules/1")

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN_RESOURCE"
