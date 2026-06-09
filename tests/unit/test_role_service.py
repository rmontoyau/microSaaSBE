from datetime import datetime

import pytest

from app.modules.exceptions.role_exceptions import (
    RoleAlreadyExistsException,
    RoleNotFoundException,
)
from app.modules.schemas.role_schema import (
    AssignPermissionsRequest,
    RoleCreate,
    RolePaginatedResponse,
    RoleResponse,
    RoleUpdate,
)
from app.modules.services.role_service import RoleService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_role(mocker, role_id: int = 1, name: str = "admin"):
    m = mocker.MagicMock()
    m.id = role_id
    m.name = name
    m.display_name = name
    m.description = None
    m.is_system_role = False
    m.created_at = datetime(2024, 1, 1)
    m.updated_at = datetime(2024, 1, 1)
    m.permissions = []
    return m


def _patch_service(mocker):
    mock_session = mocker.MagicMock()
    mocker.patch("app.modules.services.role_service.SessionLocal", return_value=mock_session)
    mock_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.role_service.RoleRepository", return_value=mock_repo)
    return mock_session, mock_repo


# ---------------------------------------------------------------------------
# create
# ---------------------------------------------------------------------------

def test_create_role_success(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_role = _mock_role(mocker)

    mock_repo.get_by_name.return_value = None
    mock_repo.create.return_value = mock_role

    result = RoleService().create(RoleCreate(display_name="admin", description=None))

    assert isinstance(result, RoleResponse)
    assert result.name == "admin"
    mock_repo.get_by_name.assert_called_once_with("admin")
    mock_repo.create.assert_called_once()
    mock_session.commit.assert_called_once()


def test_create_role_already_exists(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = mocker.MagicMock()

    with pytest.raises(RoleAlreadyExistsException):
        RoleService().create(RoleCreate(display_name="admin", description=None))

    mock_repo.create.assert_not_called()


def test_create_role_db_error_rolls_back(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = None
    mock_repo.create.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError):
        RoleService().create(RoleCreate(display_name="admin", description=None))

    mock_session.rollback.assert_called_once()
    mock_session.commit.assert_not_called()


# ---------------------------------------------------------------------------
# get_by_id
# ---------------------------------------------------------------------------

def test_get_by_id_success(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_id.return_value = _mock_role(mocker)

    result = RoleService().get_by_id(1)

    assert isinstance(result, RoleResponse)
    mock_repo.get_by_id.assert_called_once_with(1)


def test_get_by_id_not_found(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_id.return_value = None

    with pytest.raises(RoleNotFoundException):
        RoleService().get_by_id(999)


# ---------------------------------------------------------------------------
# get_all
# ---------------------------------------------------------------------------

def test_get_all_success(mocker):
    _, mock_repo = _patch_service(mocker)
    roles = [_mock_role(mocker, role_id=i, name=f"role_{i}") for i in range(1, 4)]
    mock_repo.get_all.return_value = (roles, 3)

    result = RoleService().get_all(page=1, page_size=20)

    assert isinstance(result, RolePaginatedResponse)
    assert result.total_rows == 3
    assert result.total_pages == 1
    assert len(result.rows) == 3
    mock_repo.get_all.assert_called_once_with(1, 20)


def test_get_all_empty(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_all.return_value = ([], 0)

    result = RoleService().get_all(page=1, page_size=20)

    assert result.rows == []
    assert result.total_rows == 0
    assert result.total_pages == 0


def test_get_all_pagination_calculation(mocker):
    _, mock_repo = _patch_service(mocker)
    roles = [_mock_role(mocker, role_id=i) for i in range(1, 6)]
    mock_repo.get_all.return_value = (roles, 21)

    result = RoleService().get_all(page=1, page_size=10)

    assert result.total_pages == 3


# ---------------------------------------------------------------------------
# update
# ---------------------------------------------------------------------------

def test_update_success(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    updated_role = _mock_role(mocker, name="editor")
    mock_repo.get_by_name.return_value = None
    mock_repo.update.return_value = updated_role

    result = RoleService().update(1, RoleUpdate(display_name="editor", description=None))

    assert isinstance(result, RoleResponse)
    assert result.name == "editor"
    mock_session.commit.assert_called_once()


def test_update_not_found(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = None
    mock_repo.update.return_value = None

    with pytest.raises(RoleNotFoundException):
        RoleService().update(999, RoleUpdate(display_name="editor", description=None))


def test_update_name_conflict_with_different_role(mocker):
    _, mock_repo = _patch_service(mocker)
    existing = _mock_role(mocker, role_id=99, name="editor")
    mock_repo.get_by_name.return_value = existing

    with pytest.raises(RoleAlreadyExistsException):
        RoleService().update(1, RoleUpdate(display_name="editor", description=None))

    mock_repo.update.assert_not_called()


def test_update_same_role_name_is_allowed(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    same_role = _mock_role(mocker, role_id=1, name="admin")
    mock_repo.get_by_name.return_value = same_role
    mock_repo.update.return_value = same_role

    result = RoleService().update(1, RoleUpdate(display_name="admin", description=None))

    assert isinstance(result, RoleResponse)
    mock_session.commit.assert_called_once()


def test_update_db_error_rolls_back(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = None
    mock_repo.update.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError):
        RoleService().update(1, RoleUpdate(display_name="editor", description=None))

    mock_session.rollback.assert_called_once()


# ---------------------------------------------------------------------------
# delete
# ---------------------------------------------------------------------------

def test_delete_success(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.delete.return_value = True

    RoleService().delete(1)

    mock_repo.delete.assert_called_once_with(1)
    mock_session.commit.assert_called_once()


def test_delete_not_found(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.delete.return_value = False

    with pytest.raises(RoleNotFoundException):
        RoleService().delete(999)


def test_delete_db_error_rolls_back(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.delete.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError):
        RoleService().delete(1)

    mock_session.rollback.assert_called_once()


# ---------------------------------------------------------------------------
# assign_permissions
# ---------------------------------------------------------------------------

def test_assign_permissions_success(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_role = _mock_role(mocker)
    mock_perm_1 = mocker.MagicMock()
    mock_perm_1.name = "users.read"
    mock_perm_2 = mocker.MagicMock()
    mock_perm_2.name = "users.create"

    mock_repo.get_by_name.return_value = mock_role
    mock_repo.get_permissions_by_names.return_value = [mock_perm_1, mock_perm_2]

    result = RoleService().assign_permissions(
        AssignPermissionsRequest(role="admin", permissions=["users.read", "users.create"])
    )

    assert isinstance(result, RoleResponse)
    assert mock_role.permissions == [mock_perm_1, mock_perm_2]
    mock_repo.get_permissions_by_names.assert_called_once_with(["users.read", "users.create"])
    mock_session.commit.assert_called_once()


def test_assign_permissions_role_not_found(mocker):
    _, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = None

    with pytest.raises(RoleNotFoundException):
        RoleService().assign_permissions(
            AssignPermissionsRequest(role="ghost", permissions=["users.read"])
        )

    mock_repo.get_permissions_by_names.assert_not_called()


def test_assign_permissions_nonexistent_permissions_ignored(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_role = _mock_role(mocker)
    existing_perm = mocker.MagicMock()
    existing_perm.name = "users.read"

    mock_repo.get_by_name.return_value = mock_role
    mock_repo.get_permissions_by_names.return_value = [existing_perm]

    result = RoleService().assign_permissions(
        AssignPermissionsRequest(
            role="admin",
            permissions=["users.read", "nonexistent.perm"],
        )
    )

    assert isinstance(result, RoleResponse)
    assert mock_role.permissions == [existing_perm]
    mock_session.commit.assert_called_once()


def test_assign_permissions_empty_list_clears_all(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_role = _mock_role(mocker)

    mock_repo.get_by_name.return_value = mock_role
    mock_repo.get_permissions_by_names.return_value = []

    RoleService().assign_permissions(
        AssignPermissionsRequest(role="admin", permissions=[])
    )

    assert mock_role.permissions == []
    mock_session.commit.assert_called_once()


def test_assign_permissions_db_error_rolls_back(mocker):
    mock_session, mock_repo = _patch_service(mocker)
    mock_repo.get_by_name.return_value = _mock_role(mocker)
    mock_repo.get_permissions_by_names.side_effect = RuntimeError("db error")

    with pytest.raises(RuntimeError):
        RoleService().assign_permissions(
            AssignPermissionsRequest(role="admin", permissions=["users.read"])
        )

    mock_session.rollback.assert_called_once()
