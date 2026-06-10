import hashlib
import unicodedata
import uuid
from functools import wraps
from flask import g

from app.modules.exceptions.user_exceptions import ForbiddenResourceException



def generate_uuid() -> str:
    return str(uuid.uuid4())


def generate_activation_token(user_email: str, user_name: str) -> str:
    salt = str(uuid.uuid4())
    raw = user_email + user_name + salt
    return hashlib.sha256(raw.encode()).hexdigest()

def to_snake_case(display_name: str) -> str:
    """Convert display_name to name: remove accents, lowercase it, and replace spaces with _."""
    normalized = unicodedata.normalize("NFD", display_name)
    without_accents = "".join(c for c in normalized if unicodedata.category(c) != "Mn")
    return without_accents.lower().replace(" ", "_")

def can(permission: str):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user_permissions = {p for p in g.user.permissions}
            if permission not in user_permissions:
                raise ForbiddenResourceException("Permisos insuficientes")
            return f(*args, **kwargs)
        return decorated
    return decorator