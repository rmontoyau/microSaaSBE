import hashlib
import uuid


def generate_uuid() -> str:
    return str(uuid.uuid4())


def generate_activation_token(user_email: str, user_name: str) -> str:
    salt = str(uuid.uuid4())
    raw = user_email + user_name + salt
    return hashlib.sha256(raw.encode()).hexdigest()
