import pytest
from flask import Flask

from app.api.error_handlers import register_error_handlers
from app.api.v1.module import module_bp
from app.api.v1.plans import plans_bp
from app.api.v1.role import role_bp
from app.api.v1.subscriptions import subscriptions_bp
from app.api.v1.tenant import tenant_bp
from app.api.v1.users import users_bp


@pytest.fixture
def app() -> Flask:
    test_app = Flask(__name__)
    test_app.config["TESTING"] = True
    test_app.register_blueprint(tenant_bp, url_prefix="/api/v1/tenant")
    test_app.register_blueprint(users_bp, url_prefix="/api/v1/users")
    test_app.register_blueprint(module_bp, url_prefix="/api/v1/modules")
    test_app.register_blueprint(role_bp, url_prefix="/api/v1/roles")
    test_app.register_blueprint(plans_bp, url_prefix="/api/v1/plans")
    test_app.register_blueprint(subscriptions_bp, url_prefix="/api/v1/subscriptions")
    register_error_handlers(test_app)
    return test_app


@pytest.fixture
def client(app: Flask):
    return app.test_client()
