import hashlib
import unicodedata
import uuid


def generate_uuid() -> str:
    return str(uuid.uuid4())


def generate_activation_token(user_email: str, user_name: str) -> str:
    salt = str(uuid.uuid4())
    raw = user_email + user_name + salt
    return hashlib.sha256(raw.encode()).hexdigest()

def to_snake_case(display_name: str) -> str:
    """Convierte display_name a name: elimina tildes, pasa a minúsculas y reemplaza espacios por _."""
    normalized = unicodedata.normalize("NFD", display_name)
    without_accents = "".join(c for c in normalized if unicodedata.category(c) != "Mn")
    return without_accents.lower().replace(" ", "_")