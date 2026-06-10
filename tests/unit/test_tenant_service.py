from datetime import datetime

import pytest

from app.modules.exceptions.tenant_exceptions import (
    TenantAlreadyExistsException,
    TenantNotFoundException,
)
from app.modules.exceptions.user_exceptions import UserAlreadyExistsException
from app.modules.schemas.tenant_schema import (
    TenantCreate,
    TenantOwnerCreate,
    TenantPaginatedResponse,
    TenantResponse,
    TenantUpdate,
    TenantWithOwnerCreate,
)
from app.modules.services.tenant_service import TenantService


def _mock_tenant(mocker, tenant_id: int = 1, name: str = "Test Tenant", email: str = "tenant@test.com"):
    m = mocker.MagicMock()
    m.id = tenant_id
    m.uuid = "tenant-uuid-1234"
    m.name = name
    m.email = email
    m.status = "pending"
    m.is_individual = True
    m.created_at = datetime(2024, 1, 1)
    m.updated_at = datetime(2024, 1, 1)
    return m


def _mock_user(mocker, user_id: int = 1):
    m = mocker.MagicMock()
    m.id = user_id
    m.uuid = "user-uuid-1234"
    m.name = "Owner"
    m.email = "owner@test.com"
    m.status = "pending"
    m.is_system_user = False
    m.activation_token = "abc123"
    m.created_at = datetime(2024, 1, 1)
    m.updated_at = datetime(2024, 1, 1)
    m.tenants = []
    return m


def _patch_service(mocker):
    mock_session = mocker.MagicMock()
    mocker.patch("app.modules.services.tenant_service.SessionLocal", return_value=mock_session)
    mock_tenant_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.tenant_service.TenantRepository", return_value=mock_tenant_repo)
    mock_user_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.tenant_service.UserRepository", return_value=mock_user_repo)
    mock_role_repo = mocker.MagicMock()
    mocker.patch("app.modules.services.tenant_service.RoleRepository", return_value=mock_role_repo)
    return mock_session, mock_tenant_repo, mock_user_repo


def test_create_tenant_success(mocker):
    mock_session, mock_tenant_repo, mock_user_repo = _patch_service(mocker)
    mock_tenant = _mock_tenant(mocker)
    mock_user = _mock_user(mocker)

    mock_tenant_repo.get_by_email.return_value = None
    mock_tenant_repo.get_by_name.return_value = None
    mock_user_repo.get_by_email.return_value = None
    mock_tenant_repo.create.return_value = mock_tenant
    mock_user_repo.create.return_value = mock_user
    mock_user_repo.add_user_to_tenant.return_value = None

    data = TenantWithOwnerCreate(
        tenant=TenantCreate(name="Test Tenant", email="tenant@test.com"),
        user=TenantOwnerCreate(name="Owner", email="owner@test.com"),
    )

    result = TenantService().create(data)

    assert isinstance(result, TenantResponse)
    assert result.name == "Test Tenant"
    assert result.email == "tenant@test.com"
    mock_session.commit.assert_called_once()
    mock_user_repo.add_user_to_tenant.assert_called_once_with(mock_user.id, mock_tenant.id)


def test_create_tenant_email_already_exists(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant_repo.get_by_email.return_value = mocker.MagicMock()

    data = TenantWithOwnerCreate(
        tenant=TenantCreate(name="Test", email="existing@test.com"),
        user=TenantOwnerCreate(name="Owner", email="owner@test.com"),
    )

    with pytest.raises(TenantAlreadyExistsException):
        TenantService().create(data)


def test_create_tenant_name_already_exists(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant_repo.get_by_email.return_value = None
    mock_tenant_repo.get_by_name.return_value = mocker.MagicMock()

    data = TenantWithOwnerCreate(
        tenant=TenantCreate(name="Existing", email="new@test.com"),
        user=TenantOwnerCreate(name="Owner", email="owner@test.com"),
    )

    with pytest.raises(TenantAlreadyExistsException):
        TenantService().create(data)


def test_create_tenant_user_email_already_exists(mocker):
    _, mock_tenant_repo, mock_user_repo = _patch_service(mocker)
    mock_tenant_repo.get_by_email.return_value = None
    mock_tenant_repo.get_by_name.return_value = None
    mock_user_repo.get_by_email.return_value = mocker.MagicMock()

    data = TenantWithOwnerCreate(
        tenant=TenantCreate(name="Test", email="tenant@test.com"),
        user=TenantOwnerCreate(name="Owner", email="existing@test.com"),
    )

    with pytest.raises(UserAlreadyExistsException):
        TenantService().create(data)


def test_get_tenant_by_id_success(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant_repo.get_by_id.return_value = _mock_tenant(mocker)

    result = TenantService().get_by_id(1)

    assert isinstance(result, TenantResponse)
    assert result.id == 1
    mock_tenant_repo.get_by_id.assert_called_once_with(1)


def test_get_tenant_by_id_not_found(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant_repo.get_by_id.return_value = None

    with pytest.raises(TenantNotFoundException):
        TenantService().get_by_id(999)


def test_get_all_tenants(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    tenants = [_mock_tenant(mocker, i) for i in range(1, 4)]
    mock_tenant_repo.get_all.return_value = (tenants, 3)

    result = TenantService().get_all(page=1, page_size=20)

    assert isinstance(result, TenantPaginatedResponse)
    assert result.total_rows == 3
    assert result.total_pages == 1
    assert len(result.rows) == 3


def test_update_tenant_success(mocker):
    mock_session, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant = _mock_tenant(mocker, email="old@test.com")

    mock_tenant_repo.get_by_id.return_value = mock_tenant
    mock_tenant_repo.get_by_email.return_value = None
    mock_tenant_repo.update.return_value = None

    result = TenantService().update(1, TenantUpdate(email="new@test.com"))

    assert isinstance(result, TenantResponse)
    mock_session.commit.assert_called_once()


def test_update_tenant_not_found(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant_repo.get_by_id.return_value = None

    with pytest.raises(TenantNotFoundException):
        TenantService().update(999, TenantUpdate(name="New"))


def test_update_tenant_email_conflict(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant_repo.get_by_id.return_value = _mock_tenant(mocker, email="original@test.com")
    mock_tenant_repo.get_by_email.return_value = _mock_tenant(mocker, tenant_id=2, email="taken@test.com")

    with pytest.raises(TenantAlreadyExistsException):
        TenantService().update(1, TenantUpdate(email="taken@test.com"))


def test_search_tenants(mocker):
    _, mock_tenant_repo, _ = _patch_service(mocker)
    mock_tenant_repo.get_by_filters.return_value = ([_mock_tenant(mocker)], 1)

    result = TenantService().search("test", page=1, page_size=20)

    assert isinstance(result, TenantPaginatedResponse)
    assert result.total_rows == 1
    mock_tenant_repo.get_by_filters.assert_called_once_with("test", 1, 20)
