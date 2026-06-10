import pytest
from types import SimpleNamespace

from flask import Flask, g

from app.api.error_handlers import register_error_handlers
from app.api.v1.module import module_bp
from app.api.v1.role import role_bp
from app.api.v1.tenant import tenant_bp
from app.api.v1.users import users_bp

ALL_PERMISSIONS: list[str] = [
    "system_modules.create", "system_modules.read", "system_modules.update", "system_modules.delete",
    "system_roles.create", "system_roles.read", "system_roles.update", "system_roles.delete",
    "system_tenant.read", "system_tenant.create", "system_tenant.update", "system_tenant.delete",
    "tenant.read", "tenant.create", "tenant.update", "tenant.delete",
    "tenant_users.read", "tenant_users.create", "tenant_users.update", "tenant_users.delete",
    "system_users.create", "system_users.read", "system_users.update", "system_users.delete",
]


def _build_app(permissions: list[str]) -> Flask:
    test_app = Flask(__name__)
    test_app.config["TESTING"] = True

    @test_app.before_request
    def set_mock_user() -> None:
        g.user = SimpleNamespace(permissions=permissions, tenant_id=1)

    test_app.register_blueprint(tenant_bp, url_prefix="/api/v1/tenant")
    test_app.register_blueprint(users_bp, url_prefix="/api/v1/users")
    test_app.register_blueprint(module_bp, url_prefix="/api/v1/modules")
    test_app.register_blueprint(role_bp, url_prefix="/api/v1/roles")
    register_error_handlers(test_app)
    return test_app


@pytest.fixture
def app() -> Flask:
    return _build_app(ALL_PERMISSIONS)


@pytest.fixture
def client(app: Flask):
    return app.test_client()


@pytest.fixture
def forbidden_client():
    return _build_app([]).test_client()
