from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración del backend FastAPI de estudIAmx."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str | None = None
    supabase_url: str | None = None
    supabase_jwt_secret: str | None = None
    supabase_jwt_aud: str = "authenticated"
    cors_origins: str = "http://localhost:5173"
    pilot_whitelist_emails: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def pilot_whitelist_set(self) -> set[str]:
        return {
            email.strip().lower()
            for email in self.pilot_whitelist_emails.split(",")
            if email.strip()
        }
