from pydantic_settings import BaseSettings
from typing import Optional
import secrets

class Settings(BaseSettings):
    APP_NAME: str = "SENTINEL"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = secrets.token_hex(32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8000"]
    DATABASE_URL: str = "postgresql+asyncpg://sentinel:sentinel_pass@localhost:5432/sentinel_db"
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_TTL_SECONDS: int = 3600
    RABBITMQ_URL: str = "amqp://sentinel:sentinel_rabbit@localhost:5672/"
    RABBITMQ_EXCHANGE: str = "sentinel.events"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1"
    OLLAMA_FAST_MODEL: str = "phi3"
    OLLAMA_TIMEOUT_SECONDS: int = 120
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_COLLECTION_NAME: str = "sentinel_knowledge"
    OPA_URL: str = "http://localhost:8181"
    OPA_POLICY_PATH: str = "/v1/data/sentinel/governance"
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    OTEL_SERVICE_NAME: str = "sentinel-backend"
    HALLUCINATION_RISK_THRESHOLD: float = 0.7
    RAG_TOP_K: int = 5
    MAX_RESPONSE_TOKENS: int = 2048
    INJECTION_DETECTION_THRESHOLD: float = 0.85
    MAX_VIOLATIONS_BEFORE_BLOCK: int = 3
    ACTIVE_FRAMEWORKS: list[str] = ["EU_AI_ACT", "NIST_AI_RMF", "SOC2"]
    AUDIT_RETENTION_DAYS: int = 365
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
