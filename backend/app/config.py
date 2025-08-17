import os
from typing import Any, Dict, Optional

from pydantic import validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration settings."""
    
    # Database
    DATABASE_URL: str = "postgresql://username:password@localhost:5432/readcast"
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "readcast"
    DATABASE_USER: str = "username"
    DATABASE_PASSWORD: str = "password"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # JWT
    JWT_SECRET_KEY: str = "your-super-secret-jwt-key-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    
    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""  # Service role key for server-side operations
    SUPABASE_ANON_KEY: str = ""  # Anonymous key for client-side operations
    SUPABASE_STORAGE_BUCKET: str = "readcast-files"
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # File handling
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_FILE_TYPES: list = [".pdf", ".epub", ".txt", ".docx"]
    
    # TTS Settings
    TTS_PROVIDER: str = "openai"  # "openai" or "coqui"
    TTS_VOICE: str = "alloy"  # For OpenAI TTS
    TTS_CHUNK_SIZE: int = 4000  # Characters per TTS chunk
    
    @validator("DATABASE_URL", pre=True)
    def build_database_url(cls, v: Optional[str], values: Dict[str, Any]) -> str:
        """Build database URL from components if not provided."""
        if v and v != "postgresql://username:password@localhost:5432/readcast":
            return v
        
        host = values.get("DATABASE_HOST", "localhost")
        port = values.get("DATABASE_PORT", 5432)
        name = values.get("DATABASE_NAME", "readcast")
        user = values.get("DATABASE_USER", "username")
        password = values.get("DATABASE_PASSWORD", "password")
        
        return f"postgresql://{user}:{password}@{host}:{port}/{name}"
    
    @validator("CELERY_BROKER_URL", pre=True)
    def build_celery_broker_url(cls, v: Optional[str], values: Dict[str, Any]) -> str:
        """Build Celery broker URL from Redis settings if not provided."""
        if v and v != "redis://localhost:6379/0":
            return v
            
        return values.get("REDIS_URL", "redis://localhost:6379/0")
    
    @validator("CELERY_RESULT_BACKEND", pre=True)
    def build_celery_result_backend(cls, v: Optional[str], values: Dict[str, Any]) -> str:
        """Build Celery result backend URL from Redis settings if not provided."""
        if v and v != "redis://localhost:6379/0":
            return v
            
        return values.get("REDIS_URL", "redis://localhost:6379/0")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


# Celery configuration
class CeleryConfig:
    """Celery configuration class."""
    
    broker_url = settings.CELERY_BROKER_URL
    result_backend = settings.CELERY_RESULT_BACKEND
    
    # Task configuration
    task_serializer = "json"
    accept_content = ["json"]
    result_serializer = "json"
    timezone = "UTC"
    enable_utc = True
    
    # Task routing
    task_routes = {
        "app.books.tasks.process_book": {"queue": "book_processing"},
        "app.books.tasks.segment_chapters": {"queue": "ai_processing"},
        "app.books.tasks.generate_audio": {"queue": "tts_processing"},
    }
    
    # Worker configuration
    worker_prefetch_multiplier = 1
    task_acks_late = True
    worker_max_tasks_per_child = 1000
    
    # Retry configuration
    task_default_retry_delay = 60  # 1 minute
    task_max_retries = 3


celery_config = CeleryConfig()
