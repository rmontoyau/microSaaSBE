from datetime import datetime

import pytest

from app.modules.exceptions.user_exceptions import (
    ForbiddenResourceException,
    UserAlreadyExistsException,
    UserNotFoundException,
)
from app.modules.schemas.user_schema import (
    UserCreate,
    UserPaginatedResponse,
    UserResponse,
    UserUpdate,
)
from app.modules.services.user_service import UserService


def _mock_user(mocker, user_id: int = 1, tenant_ids: list[int] | None = None):
    m = mocker.MagicMock()
    m.id = user_id
    m.uuid = "user-uuid-1234"
    m.name = "Test User"
    m.email = "user@test.com"
    m.status = "pending"
    m.is_system_user = True
    m.activation_token = "token123"
    m.created_at = datetime(2024, 1, 1)
    m.updated_at = datetime(2024, 1, 1)
    if tenant_ids:
        tenant_mocks = []
        for tid in tenant_ids:
            t = mocker.MagicMock()
            t.id = tid
            tenant_mocks.append(t)
        m.tenants = tenant_mocks
    else:
        m.tenants = []
    return m


def _patch_service(mocker):
    mock_session = mocker.MagicMock()
    mocker.patch("app.modules.services.user_service.SessionLocal", return_value=mock_session)
    mock_user_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.user_service.UserRepository", return_value=mock_user_repo)
    mock_tenant_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.user_service.TenantRepository", return_value=mock_tenant_repo)
    return mock_session, mock_user_repo, mock_tenant_repo


def test_create_system_user_success(mocker):
    mock_session, mock_user_repo, _ = _patch_service(mocker)
    mock_user = _mock_user(mocker)
    mock_user.is_system_user = True

    mock_user_repo.get_by_email.return_value = None
    mock_user_repo.create.return_value = mock_user

    result = UserService().create_system_user(UserCreate(name="Test User", email="user@test.com"))

    assert isinstance(result, UserResponse)
    assert result.is_system_user is True
    mock_session.commit.assert_called_once()


def test_create_system_user_email_exists(mocker):
    _, mock_user_repo, _ = _patch_service(mocker)
    mock_user_repo.get_by_email.return_value = mocker.MagicMock()

    with pytest.raises(UserAlreadyExistsException):
        UserService().create_system_user(UserCreate(name="Test", email="existing@test.com"))


def test_get_user_by_id_success_no_tenant(mocker):
    _, mock_user_repo, _ = _patch_service(mocker)
    mock_user = _mock_user(mocker)
    mock_user_repo.get_by_id.return_value = mock_user

    result = UserService().get_by_id(1, tenant_id=None)

    assert isinstance(result, UserResponse)
    mock_user_repo.get_by_id.assert_called_once_with(1)


def test_get_user_by_id_not_found(mocker):
    _, mock_user_repo, _ = _patch_service(mocker)
    mock_user_repo.get_by_id.return_value = None

    with pytest.raises(UserNotFoundException):
        UserService().get_by_id(999)


def test_get_user_by_id_forbidden(mocker):
    _, mock_user_repo, _ = _patch_service(mocker)
    mock_user_repo.get_by_id.return_value = _mock_user(mocker, tenant_ids=[99])

    with pytest.raises(ForbiddenResourceException):
        UserService().get_by_id(1, tenant_id=1)


def test_get_all_users_with_tenant(mocker):
    _, mock_user_repo, mock_tenant_repo = _patch_service(mocker)
    users = [_mock_user(mocker, tenant_ids=[5])]
    tenant = mocker.MagicMock()
    tenant.id = 5
    mock_tenant_repo.get_by_uuid.return_value = tenant
    mock_user_repo.get_all.return_value = (users, 1)

    result = UserService().get_all(page=1, page_size=20, tenant_uuid="tenant-uuid")

    assert isinstance(result, UserPaginatedResponse)
    assert result.total_rows == 1
    mock_tenant_repo.get_by_uuid.assert_called_once_with("tenant-uuid")
    mock_user_repo.get_all.assert_called_once_with(1, 20, 5)


def test_update_user_forbidden(mocker):
    _, mock_user_repo, _ = _patch_service(mocker)
    mock_user_repo.get_by_id.return_value = _mock_user(mocker, tenant_ids=[99])

    with pytest.raises(ForbiddenResourceException):
        UserService().update(1, UserUpdate(name="New Name"), tenant_id=1)


def test_search_users_with_tenant(mocker):
    _, mock_user_repo, mock_tenant_repo = _patch_service(mocker)
    users = [_mock_user(mocker, tenant_ids=[5])]
    tenant = mocker.MagicMock()
    tenant.id = 5
    mock_tenant_repo.get_by_uuid.return_value = tenant
    mock_user_repo.get_by_filters.return_value = (users, 1)

    result = UserService().search("test", page=1, page_size=20, tenant_uuid="tenant-uuid")

    assert isinstance(result, UserPaginatedResponse)
    assert result.total_rows == 1
    mock_tenant_repo.get_by_uuid.assert_called_once_with("tenant-uuid")
    mock_user_repo.get_by_filters.assert_called_once_with("test", 1, 20, 5)
