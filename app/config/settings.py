import os
from dotenv import load_dotenv
from pydantic import BaseModel
load_dotenv() 
class Settings(BaseModel):
    """Configuración de la aplicación, cargada desde variables de entorno."""

    APP_NAME: str = os.getenv("APP_NAME", "micro-saas-be")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "dev")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    API_PREFIX: str = os.getenv("API_PREFIX", "/api/v1")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "root")
    DB_NAME: str = os.getenv("DB_NAME", "saas_local")
    DB_USER: str = os.getenv("DB_USER", "saas_user")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "saas_pass")
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", 3306))
    
settings = Settings()