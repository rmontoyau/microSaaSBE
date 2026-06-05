from flask import Flask

from api.error_handlers import register_error_handlers
from api.v1.health_controller import health_bp
from api.v1.module import module_bp
from api.v1.role import role_bp
from api.v1.tenant import tenant_bp
from api.v1.users import users_bp


def register_routes(app: Flask) -> None:
    api_prefix = "/api/v1"
    app.register_blueprint(tenant_bp, url_prefix=f"{api_prefix}/tenant")
    app.register_blueprint(users_bp, url_prefix=f"{api_prefix}/user")
    app.register_blueprint(health_bp, url_prefix=f"{api_prefix}/health")
    app.register_blueprint(module_bp, url_prefix=f"{api_prefix}/modules")
    app.register_blueprint(role_bp, url_prefix=f"{api_prefix}/roles")
    register_error_handlers(app)