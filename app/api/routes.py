from flask import Flask
from api.v1.health_controller import health_bp
from api.v1.tenant import tenant_bp
from api.v1.users import users_bp
def register_routes(app: Flask):
    api_prefix = "/api/v1"
    app.register_blueprint(tenant_bp, url_prefix=f"{api_prefix}/tenant")
    app.register_blueprint(users_bp, url_prefix=f"{api_prefix}/user")
    app.register_blueprint(health_bp, url_prefix=f"{api_prefix}/health")