from __future__ import annotations

from typing import Protocol
from uuid import UUID

from psycopg_pool import ConnectionPool

from estudiamx_api.schemas import AspiranteProfile, AspiranteUpdate


class AspiranteRepository(Protocol):
    def is_email_whitelisted(self, email: str) -> bool: ...

    def get_or_create_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        default_nombre: str | None = None,
    ) -> AspiranteProfile: ...

    def update_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        update: AspiranteUpdate,
        default_nombre: str | None = None,
    ) -> AspiranteProfile: ...

    def close(self) -> None: ...


class InMemoryAspiranteRepository:
    """Repositorio en memoria para pruebas determinísticas y desarrollo sin DB."""

    def __init__(self, whitelisted_emails: set[str] | None = None) -> None:
        self._whitelist = {email.strip().lower() for email in (whitelisted_emails or set()) if email.strip()}
        self._aspirantes: dict[UUID, AspiranteProfile] = {}

    def is_email_whitelisted(self, email: str) -> bool:
        return email.strip().lower() in self._whitelist

    def get_or_create_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        normalized_email = email.strip().lower()
        existing = self._aspirantes.get(aspirante_id)
        if existing is not None:
            if existing.email != normalized_email:
                existing = existing.model_copy(update={"email": normalized_email})
                self._aspirantes[aspirante_id] = existing
            return existing

        profile = AspiranteProfile(
            aspirante_id=aspirante_id,
            email=normalized_email,
            nombre=default_nombre,
            tema_preferido="claro",
            rol="aspirante",
        )
        self._aspirantes[aspirante_id] = profile
        return profile

    def update_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        update: AspiranteUpdate,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        current = self.get_or_create_aspirante(
            aspirante_id=aspirante_id,
            email=email,
            default_nombre=default_nombre,
        )
        changes: dict[str, object] = {}
        if "nombre" in update.model_fields_set:
            changes["nombre"] = update.nombre
        if "tema_preferido" in update.model_fields_set and update.tema_preferido is not None:
            changes["tema_preferido"] = update.tema_preferido
        updated = current.model_copy(update=changes)
        self._aspirantes[aspirante_id] = updated
        return updated

    def close(self) -> None:
        return None


class PostgresAspiranteRepository:
    """Repositorio PostgreSQL/Supabase para pilot_whitelist y aspirantes."""

    def __init__(
        self,
        database_url: str,
        *,
        fallback_whitelist: set[str] | None = None,
    ) -> None:
        self._pool = ConnectionPool(conninfo=database_url, min_size=1, max_size=5, open=True)
        self._fallback_whitelist = {
            email.strip().lower() for email in (fallback_whitelist or set()) if email.strip()
        }

    def is_email_whitelisted(self, email: str) -> bool:
        normalized = email.strip().lower()
        if normalized in self._fallback_whitelist:
            return True
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT public.is_email_whitelisted(%s)", (normalized,))
            row = cur.fetchone()
            return bool(row and row[0])

    def get_or_create_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        normalized = email.strip().lower()
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO public.aspirantes (id, email, nombre)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO UPDATE
                        SET email = EXCLUDED.email
                    RETURNING id, email::text, nombre, tema_preferido
                    """,
                    (aspirante_id, normalized, default_nombre),
                )
                row = cur.fetchone()
            conn.commit()

        assert row is not None
        return AspiranteProfile(
            aspirante_id=row[0],
            email=row[1].lower(),
            nombre=row[2],
            tema_preferido=row[3],
            rol="aspirante",
        )

    def update_aspirante(
        self,
        aspirante_id: UUID,
        email: str,
        update: AspiranteUpdate,
        default_nombre: str | None = None,
    ) -> AspiranteProfile:
        current = self.get_or_create_aspirante(
            aspirante_id=aspirante_id,
            email=email,
            default_nombre=default_nombre,
        )
        new_nombre = update.nombre if "nombre" in update.model_fields_set else current.nombre
        new_tema = (
            update.tema_preferido
            if "tema_preferido" in update.model_fields_set and update.tema_preferido is not None
            else current.tema_preferido
        )
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.aspirantes
                    SET nombre = %s,
                        tema_preferido = %s,
                        updated_at = now()
                    WHERE id = %s
                    RETURNING id, email::text, nombre, tema_preferido
                    """,
                    (new_nombre, new_tema, aspirante_id),
                )
                row = cur.fetchone()
            conn.commit()

        assert row is not None
        return AspiranteProfile(
            aspirante_id=row[0],
            email=row[1].lower(),
            nombre=row[2],
            tema_preferido=row[3],
            rol="aspirante",
        )

    def close(self) -> None:
        self._pool.close()
