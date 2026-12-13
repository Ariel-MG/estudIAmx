from __future__ import annotations

from decimal import Decimal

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

    # --- MaIA: adaptador multimodelo (interfaz OpenAI-compatible / LiteLLM) ---
    maia_habilitada: bool = True
    maia_local_base_url: str | None = None
    maia_local_model: str = "local"
    maia_local_api_key: str | None = None
    maia_local_reasoning_effort: str | None = None
    maia_fallback_base_url: str | None = None
    maia_fallback_model: str = "gemini-2.5-flash"
    maia_fallback_api_key: str | None = None
    maia_fallback_usd_por_millon_entrada: Decimal = Decimal("0.30")
    maia_fallback_usd_por_millon_salida: Decimal = Decimal("2.50")
    maia_tope_mensual_usd: Decimal = Decimal(5)
    maia_timeout_primer_fragmento_s: float = 12.0
    maia_plazo_total_s: float = 85.0
    maia_max_tokens_salida: int = 400
    # Capacidad de contexto del modelo local (acotada por los 16 GB de VRAM de silver-moose).
    # Si la consulta (p. ej. fragmentos de un PDF de Material personal) la excede, MaIA usa
    # directamente el respaldo (Gemini) con el tope mensual.
    maia_local_max_tokens_entrada: int = 6000

    # --- Material personal: Storage privado de Supabase (solo backend usa la service key) ---
    supabase_service_role_key: str | None = None
    material_bucket: str = "material-personal"
    material_max_mb: int = 20
    material_max_por_aspirante: int = 20
    material_max_tokens_contexto: int = 12000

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
