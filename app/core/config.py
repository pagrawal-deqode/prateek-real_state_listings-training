
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # ----------------------------------------
    # Database
    # ----------------------------------------

    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None

    # ----------------------------------------
    # JWT
    # ----------------------------------------

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ----------------------------------------
    # CORS
    # ----------------------------------------

    CORS_ORIGINS: list[str] = [
        "http://localhost:3000"
    ]

    # ----------------------------------------
    # Redis
    # ----------------------------------------

    REDIS_CACHE_URL: str = "redis://localhost:6379/0"
    REDIS_RATE_LIMIT_URL: str = "redis://localhost:6379/3"

    # ----------------------------------------
    # Celery
    # ----------------------------------------

    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # ----------------------------------------
    # Cache
    # ----------------------------------------

    CURRENT_USER_CACHE_TTL: int = 120
    USER_DATA_CACHE_TTL: int = 300

    # ----------------------------------------
    # Rate limiting
    # ----------------------------------------

    LOGIN_RATE_LIMIT: int = 5
    LOGIN_RATE_LIMIT_WINDOW: int = 60

    # ----------------------------------------
    # SMTP
    # ----------------------------------------

    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str | None = None
    SMTP_USE_TLS: bool = True

    # ----------------------------------------
    # Application
    # ----------------------------------------

    TESTING: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()