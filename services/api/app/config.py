from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://repomentor:repomentor_dev_password@localhost:5432/repomentor"
    redis_url: str = "redis://localhost:6379/0"
    celery_eager: bool = False
    session_secret: str = "unsafe-development-secret-change-me"
    web_origin: str = "http://localhost:3000"
    cookie_secure: bool = False
    github_token: str | None = None
    openai_api_key: str | None = None
    session_hours: int = 168


@lru_cache
def get_settings() -> Settings:
    return Settings()
