from flask import request, g
import logging
import os
from app.config.settings import settings
from app.modules.services.user_service import UserService

PUBLIC_ROUTES = [
    [{"path": "/api/v1/health", "methods": ["GET"]}],
    [{"path": "/api/v1/tenant", "methods": ["POST"]}],
]

def is_public_route(path, method):
    for route_group in PUBLIC_ROUTES:
        for route in route_group:
            route_path = route["path"].rstrip("/")
            if route_path == path.rstrip("/") and method in route["methods"]:
                return True
            
    print(f"Route {path} with method {method} is not public")
    return False

def handle_auth():
    
    if is_public_route(request.path, request.method):
        return None
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return {"message": "Authorization header missing or invalid"}, 401
    
    if settings.LOCAL_TESTING.lower() == "true":
        user_id = auth_header.split(" ")[1]
        g.user = UserService().auth_user(int(user_id))
        return None

    token = auth_header.split(" ")[1]
    try:
        user = UserService().get_user_from_token(token)
        g.user = user
        return None
    except Exception as e:
        logging.exception("Authentication failed", exc_info=True)
        return {"message": "Invalid or expired token"}, 401