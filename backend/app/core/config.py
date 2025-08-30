"""Application configuration."""
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_ENV: str = "development"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "sqlite:///./factuallm.db"
    
    # Security
    SECRET_KEY: str = "development-secret-key-change-in-production"
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Document Processing
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_MIME_TYPES: List[str] = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/plain",
        "text/csv",
    ]
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    
    # OCR Configuration
    ENABLE_OCR: bool = False
    TESSERACT_PATH: str = "/usr/bin/tesseract"
    OCR_LANGUAGES: str = "eng"
    
    # LLM Configuration
    ENABLE_LLM: bool = False
    LLM_PROVIDER: str = "none"
    
    # Embeddings
    EMBEDDINGS_PROVIDER: str = "local"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # Frontend
    FRONTEND_URL: str = "http://localhost:5173"
    
    # Admin
    ENABLE_ADMIN_ENDPOINTS: bool = False
    ADMIN_SECRET_KEY: str = "admin-secret-key-change-in-production"
    
    # Source Types
    VALID_SOURCE_TYPES: List[str] = ["STATE_DISCOVERY", "INVESTIGATION", "DEFENSE_INTERNAL"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()