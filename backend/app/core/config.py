from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings. Every value is required and comes from backend/.env
    (or SOLOCRM_* environment variables); see backend/.env.example."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="SOLOCRM_", extra="ignore")

    app_name: str
    mongodb_uri: str
    mongodb_db: str

    # The super admin account, created on startup if it does not exist yet.
    admin_username: str
    admin_password: str
    admin_name: str

    session_days: int
    # True when serving over HTTPS, so the session cookie is never sent in clear text.
    cookie_secure: bool
    # Public path the app is served under: "/" or, behind a proxy sub-path, e.g. "/freelancing".
    cookie_path: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
