from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, from backend/.env (or SOLOCRM_* environment variables); see
    backend/.env.example. Everything is required except the reminder email settings."""

    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="SOLOCRM_", env_ignore_empty=True, extra="ignore"
    )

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

    # Reminder emails (optional): off until the SMTP host, sender and recipients are all set.
    smtp_host: str | None = None
    smtp_port: int = 587  # 465 uses TLS from the start, any other port STARTTLS
    smtp_username: str | None = None
    smtp_password: str | None = None
    reminder_from: str | None = None
    reminder_to: str | None = None  # comma-separated addresses
    reminder_hour: int = Field(9, ge=0, le=23)  # local hour from which reminders go out
    reminder_timezone: str = "Asia/Kolkata"
    app_url: str | None = None  # public address, for links in the email

    @property
    def reminder_recipients(self) -> list[str]:
        return [a.strip() for a in (self.reminder_to or "").split(",") if a.strip()]

    @property
    def reminder_emails_enabled(self) -> bool:
        return bool(self.smtp_host and self.reminder_from and self.reminder_recipients)


@lru_cache
def get_settings() -> Settings:
    return Settings()
