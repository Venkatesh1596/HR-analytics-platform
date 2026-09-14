import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:1234@localhost:5432/hr_analytics")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "7b9e83b4c1a2d3e4f5061728394a5b6c7d8e9f0a1b2c3d4e5f6")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    PROJECT_NAME: str = "HR Analytics Platform"
    
    # Reports Export Directory
    EXPORT_DIR: str = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "exports")
    
    class Config:
        case_sensitive = True

settings = Settings()

# Ensure exports directory exists
os.makedirs(settings.EXPORT_DIR, exist_ok=True)
