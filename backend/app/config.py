from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "RepoLens API"
    environment: str = "development"
    database_url: str = "sqlite:///./repolens_dev.db"

    secret_key: str = "dev-insecure-secret-key-change-in-production"
    token_encryption_key: str = ""

    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:8000/api/auth/github/callback"
    github_public_token: str = ""

    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
