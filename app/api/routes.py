from flask import Flask

from .error_handlers import register_error_handlers
from .v1.health_controller import health_bp
from .v1.module import module_bp
from .v1.plans import plans_bp
from .v1.role import role_bp
from .v1.subscriptions import subscriptions_bp
from .v1.tenant import tenant_bp
from .v1.users import users_bp


def register_routes(app: Flask) -> None:
    api_prefix = "/api/v1"
    app.register_blueprint(tenant_bp, url_prefix=f"{api_prefix}/tenant")
    app.register_blueprint(users_bp, url_prefix=f"{api_prefix}/user")
    app.register_blueprint(health_bp, url_prefix=f"{api_prefix}/health")
    app.register_blueprint(module_bp, url_prefix=f"{api_prefix}/modules")
    app.register_blueprint(role_bp, url_prefix=f"{api_prefix}/roles")
    app.register_blueprint(plans_bp, url_prefix=f"{api_prefix}/plans")
    app.register_blueprint(subscriptions_bp, url_prefix=f"{api_prefix}/tenant/subscriptions")
    register_error_handlers(app)