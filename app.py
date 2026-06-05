from flask import Flask,jsonify

from app.api.routes import register_routes
from app.config.settings import settings





def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(settings)

    register_routes(app)
    @app.get("/routes")
    def get_routes():
        routes = []

        for rule in app.url_map.iter_rules():
            routes.append({
                "endpoint": rule.endpoint,
                "methods": sorted(rule.methods - {"HEAD", "OPTIONS"}),
                "path": str(rule),
            })

        return jsonify(routes), 200
    return app


app = create_app()

def list_routes(app: Flask):
    routes = []

    for rule in app.url_map.iter_rules():
        routes.append({
            "endpoint": rule.endpoint,
            "methods": sorted(rule.methods - {"HEAD", "OPTIONS"}),
            "path": str(rule),
        })

    return routes

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
    debug=settings.DEBUG
    )
    print(list_routes(app))