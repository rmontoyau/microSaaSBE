from datetime import datetime

import pytest

from app.modules.exceptions.module_exceptions import (
    ModuleAlreadyExistsException,
    ModuleNotFoundException,
)
from app.modules.schemas.module_schema import (
    ModuleCreate,
    ModulePaginatedResponse,
    ModuleResponse,
    ModuleUpdate,
)
from app.modules.services.module_service import ModuleService
from app.utils.utils import to_snake_case


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_module(mocker, module_id: int = 1, name: str = "gestion_usuarios"):
    m = mocker.MagicMock()
    m.id = module_id
    m.name = name
    m.display_name = "Gestión Usuarios"
    m.description = None
    m.created_at = datetime(2024, 1, 1)
    m.updated_at = datetime(2024, 1, 1)
    return m


def _patch_service(mocker):
    mock_session = mocker.MagicMock()
    mocker.patch("app.modules.services.module_service.SessionLocal", return_value=mock_session)
    mock_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.module_service.ModuleRepository", return_value=mock_repo)
    return mock_session, mock_repo


# ---------------------------------------------------------------------------
# to_snake_case
# ---------------------------------------------------------------------------

def test_to_module_name_removes_accents():
    assert to_snake_case("Gestión Usuarios") == "gestion_usuarios"


def test_to_module_name_lowercases():
    assert to_snake_case("USERS") == "users"


def test_to_module_name_replaces_spaces():
    assert to_snake_case("my module name") == "my_module_name"


def test_to_module_name_multiple_accents():
    assert to_snake_case("Configuración Básica") == "configuracion_basica"


# ---------------------------------------------------------------------------
# create
# ---------------------------------------------------------------------------

def test_create_module_success(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_module = _mock_module(mocker)

    mock_repo.get_by_name.return_value = None
    mock_repo.create.return_value = mock_module

    result = ModuleService().create(ModuleCreate(display_name="Gestión Usuarios", description=None))

    assert isinstance(result, ModuleResponse)
    assert result.name == "gestion_usuarios"
    mock_repo.get_by_name.assert_called_once_with("gestion_usuarios")
    mock_repo.create.assert_called_once_with("gestion_usuarios", "Gestión Usuarios", None)
    mock_repo.create_module_permissions.assert_called_once_with(
        mock_module.id, mock_module.name
    )
    mock_session.commit.assert_called_once()


def test_create_module_already_exists(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = mocker.MagicMock()

    with pytest.raises(ModuleAlreadyExistsException):
        ModuleService().create(ModuleCreate(display_name="Gestión Usuarios", description=None))

    mock_repo.create.assert_not_called()


def test_create_module_db_error_rolls_back(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = None
    mock_repo.create.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError):
        ModuleService().create(ModuleCreate(display_name="Test", description=None))

    mock_session.rollback.assert_called_once()
    mock_session.commit.assert_not_called()


# ---------------------------------------------------------------------------
# get_by_id
# ---------------------------------------------------------------------------

def test_get_by_id_success(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_id.return_value = _mock_module(mocker)

    result = ModuleService().get_by_id(1)

    assert isinstance(result, ModuleResponse)
    mock_repo.get_by_id.assert_called_once_with(1)


def test_get_by_id_not_found(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_id.return_value = None

    with pytest.raises(ModuleNotFoundException):
        ModuleService().get_by_id(999)


# ---------------------------------------------------------------------------
# get_all
# ---------------------------------------------------------------------------

def test_get_all_success(mocker):
    _, mock_repo = _patch_service(mocker)
    modules = [_mock_module(mocker, module_id=i) for i in range(1, 4)]
    mock_repo.get_all.return_value = (modules, 3)

    result = ModuleService().get_all(page=1, page_size=20)

    assert isinstance(result, ModulePaginatedResponse)
    assert result.total_rows == 3
    assert result.total_pages == 1
    assert len(result.rows) == 3
    mock_repo.get_all.assert_called_once_with(1, 20)


def test_get_all_empty(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_all.return_value = ([], 0)

    result = ModuleService().get_all(page=1, page_size=20)

    assert result.total_rows == 0
    assert result.total_pages == 0
    assert result.rows == []


def test_get_all_pagination_calculation(mocker):
    _, mock_repo = _patch_service(mocker)
    modules = [_mock_module(mocker, module_id=i) for i in range(1, 6)]
    mock_repo.get_all.return_value = (modules, 25)

    result = ModuleService().get_all(page=1, page_size=10)

    assert result.total_pages == 3
    assert result.total_rows == 25


# ---------------------------------------------------------------------------
# update
# ---------------------------------------------------------------------------

def test_update_success(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    updated_module = _mock_module(mocker)
    updated_module.display_name = "Nuevo Nombre"
    mock_repo.update.return_value = updated_module

    result = ModuleService().update(1, ModuleUpdate(display_name="Nuevo Nombre", description=None))

    assert isinstance(result, ModuleResponse)
    mock_repo.update.assert_called_once_with(1, ModuleUpdate(display_name="Nuevo Nombre", description=None))
    mock_session.commit.assert_called_once()


def test_update_not_found(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.update.return_value = None

    with pytest.raises(ModuleNotFoundException):
        ModuleService().update(999, ModuleUpdate(display_name="X", description=None))


def test_update_db_error_rolls_back(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.update.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError):
        ModuleService().update(1, ModuleUpdate(display_name="X", description=None))

    mock_session.rollback.assert_called_once()


# ---------------------------------------------------------------------------
# delete
# ---------------------------------------------------------------------------

def test_delete_success(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.delete.return_value = True

    ModuleService().delete(1)

    mock_repo.delete.assert_called_once_with(1)
    mock_session.commit.assert_called_once()


def test_delete_not_found(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.delete.return_value = False

    with pytest.raises(ModuleNotFoundException):
        ModuleService().delete(999)


def test_delete_db_error_rolls_back(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.delete.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError):
        ModuleService().delete(1)

    mock_session.rollback.assert_called_once()


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------

def test_search_success(mocker):
    _, mock_repo = _patch_service(mocker)
    modules = [_mock_module(mocker)]
    mock_repo.get_by_filters.return_value = (modules, 1)

    result = ModuleService().search("gestion", page=1, page_size=20)

    assert isinstance(result, ModulePaginatedResponse)
    assert result.total_rows == 1
    mock_repo.get_by_filters.assert_called_once_with("gestion", 1, 20)


def test_search_empty_results(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_filters.return_value = ([], 0)

    result = ModuleService().search("nonexistent", page=1, page_size=20)

    assert result.rows == []
    assert result.total_rows == 0
    assert result.total_pages == 0
