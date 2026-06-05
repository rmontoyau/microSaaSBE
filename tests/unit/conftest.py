import pytest
from flask import Flask

from app.api.error_handlers import register_error_handlers
from app.api.v1.tenant import tenant_bp
from app.api.v1.users import users_bp


@pytest.fixture
def app() -> Flask:
    test_app = Flask(__name__)
    test_app.config["TESTING"] = True
    test_app.register_blueprint(tenant_bp, url_prefix="/api/v1/tenant")
    test_app.register_blueprint(users_bp, url_prefix="/api/v1/users")
    register_error_handlers(test_app)
    return test_app


@pytest.fixture
def client(app: Flask):
    return app.test_client()
