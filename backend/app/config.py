from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # "local" enables sample users and relaxed cookie flags. Use "production" on AWS.
    environment: str = "local"
    # REQUIRED. Generate with: python -c "import secrets; print(secrets.token_urlsafe(64))"
    secret_key: str = Field(min_length=32)
    access_token_minutes: int = 60
    # Lifetime of the refresh cookie. Refresh tokens are stateless, so they cannot be revoked individually
    refresh_token_days: int = 7

    # Database: SQLite locally, PostgreSQL (RDS) on AWS
    database_url: str = "sqlite:///./data/schoolportal.db"

    # Google sign-in (OAuth 2.0 client ID of type "Web application")
    google_client_id: Optional[str] = None

    # Image storage: local | s3 | both
    storage_backend: str = "local"
    upload_dir: str = "./data/uploads"
    max_upload_mb: int = 5
    s3_bucket: Optional[str] = None
    s3_region: Optional[str] = None
    s3_prefix: str = "uploads"

    # Origins allowed for CORS (only needed if the frontend is on another origin)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Public URL of the frontend, used in password-reset links
    frontend_url: str = "http://localhost:5173"

    # Optional SMTP for notification mails (credentials come from env / Secrets Manager)
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: str = "noreply@schoolalumni.edu.in"

    # Allows sample users/school/content to be seeded even when ENVIRONMENT=production
    # (useful for demos on Lightsail). Off by default; set ALLOW_DEMO_DATA=true + SEED_SAMPLE_DATA=true.
    allow_demo_data: bool = False

    # First administrator, created automatically on startup in production when no admin exists yet.
    # Set ADMIN_EMAIL and ADMIN_PASSWORD in .env (docker-compose.yml passes them to the backend).
    admin_email: Optional[str] = None
    admin_password: Optional[str] = None
    admin_first_name: str = "Admin"

    # Sample users + test school (only honoured when environment == "local")
    seed_sample_data: bool = False
    # Passwords of the sample users, one per role. Required only when a sample user has to be created.
    seed_admin_password: Optional[str] = None
    seed_meo_password: Optional[str] = None
    seed_headmaster_password: Optional[str] = None
    seed_student_password: Optional[str] = None
    seed_alumni_password: Optional[str] = None

    @property
    def is_local(self) -> bool:
        return self.environment == "local"

    @property
    def cors_origin_list(self) -> list:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
