from __future__ import annotations

from typing import Protocol
from uuid import UUID

import psycopg
from psycopg_pool import ConnectionPool

from estudiamx_api.schemas import (
    AreaDivisionOut,
    AspiranteProfile,
    AspiranteUpdate,
    CarreraOut,
    ComponentePracticoOut,
    DatabaseHealthStatus,
    ExamenDetalleOut,
    InstitucionOut,
    MateriaTaxonomiaOut,
    SeccionMateriaOut,
    SeccionTeoricaOut,
    TemaTaxonomiaOut,
)


class AspiranteRepository(Protocol):
    def check_database_health(self) -> DatabaseHealthStatus: ...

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

    def list_instituciones(self) -> list[InstitucionOut]: ...

    def list_areas_by_institucion(self, institucion_id: UUID) -> list[AreaDivisionOut] | None: ...

    def list_carreras_by_area(self, area_id: UUID) -> list[CarreraOut] | None: ...

    def get_examen_by_carrera(self, carrera_id: UUID) -> ExamenDetalleOut | None: ...

    def list_materias_taxonomia(self) -> list[MateriaTaxonomiaOut]: ...

    def close(self) -> None: ...


class InMemoryAspiranteRepository:
    """Repositorio en memoria para pruebas determinísticas y desarrollo sin DB."""

    def __init__(self, whitelisted_emails: set[str] | None = None) -> None:
        self._whitelist = {
            email.strip().lower() for email in (whitelisted_emails or set()) if email.strip()
        }
        self._aspirantes: dict[UUID, AspiranteProfile] = {}

    def check_database_health(self) -> DatabaseHealthStatus:
        return "unconfigured"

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

    def list_instituciones(self) -> list[InstitucionOut]:
        return []

    def list_areas_by_institucion(self, _institucion_id: UUID) -> list[AreaDivisionOut] | None:
        return None

    def list_carreras_by_area(self, _area_id: UUID) -> list[CarreraOut] | None:
        return None

    def get_examen_by_carrera(self, _carrera_id: UUID) -> ExamenDetalleOut | None:
        return None

    def list_materias_taxonomia(self) -> list[MateriaTaxonomiaOut]:
        return []

    def close(self) -> None:
        return None


class PostgresAspiranteRepository:
    """Repositorio PostgreSQL/Supabase para pilot_whitelist, aspirantes y catálogo académico."""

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

    def check_database_health(self) -> DatabaseHealthStatus:
        try:
            with self._pool.connection(timeout=3.0) as conn, conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
            return "ok"
        except (psycopg.Error, TimeoutError, OSError):
            return "error"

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

    def list_instituciones(self) -> list[InstitucionOut]:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, slug, nombre, nombre_corto, descripcion
                FROM public.instituciones
                ORDER BY nombre_corto ASC
                """
            )
            rows = cur.fetchall()
        return [
            InstitucionOut(
                id=row[0],
                slug=row[1],
                nombre=row[2],
                nombre_corto=row[3],
                descripcion=row[4],
            )
            for row in rows
        ]

    def list_areas_by_institucion(self, institucion_id: UUID) -> list[AreaDivisionOut] | None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM public.instituciones WHERE id = %s", (institucion_id,))
            if cur.fetchone() is None:
                return None

            cur.execute(
                """
                SELECT id, institucion_id, slug, nombre, descripcion
                FROM public.areas_divisiones
                WHERE institucion_id = %s
                ORDER BY nombre ASC
                """,
                (institucion_id,),
            )
            rows = cur.fetchall()
        return [
            AreaDivisionOut(
                id=row[0],
                institucion_id=row[1],
                slug=row[2],
                nombre=row[3],
                descripcion=row[4],
            )
            for row in rows
        ]

    def list_carreras_by_area(self, area_id: UUID) -> list[CarreraOut] | None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM public.areas_divisiones WHERE id = %s", (area_id,))
            if cur.fetchone() is None:
                return None

            cur.execute(
                """
                SELECT id, area_id, slug, nombre, examen_id, nota_admision
                FROM public.carreras
                WHERE area_id = %s
                ORDER BY nombre ASC
                """,
                (area_id,),
            )
            rows = cur.fetchall()
        return [
            CarreraOut(
                id=row[0],
                area_id=row[1],
                slug=row[2],
                nombre=row[3],
                examen_id=row[4],
                nota_admision=row[5],
            )
            for row in rows
        ]

    def get_examen_by_carrera(self, carrera_id: UUID) -> ExamenDetalleOut | None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    e.id,
                    e.nombre,
                    i.nombre AS institucion_nombre,
                    a.nombre AS area_nombre,
                    c.nombre AS carrera_nombre,
                    e.num_incisos,
                    e.duracion_minutos,
                    e.total_reactivos,
                    e.reglas_ponderacion
                FROM public.carreras c
                INNER JOIN public.areas_divisiones a ON a.id = c.area_id
                INNER JOIN public.instituciones i ON i.id = a.institucion_id
                INNER JOIN public.examenes_admision e ON e.id = c.examen_id
                WHERE c.id = %s
                """,
                (carrera_id,),
            )
            exam_row = cur.fetchone()
            if exam_row is None:
                return None

            examen_id = exam_row[0]

            cur.execute(
                """
                SELECT id, nombre, orden
                FROM public.secciones_teoricas
                WHERE examen_id = %s
                ORDER BY orden ASC
                """,
                (examen_id,),
            )
            secciones_rows = cur.fetchall()

            cur.execute(
                """
                SELECT
                    sm.seccion_id,
                    m.id AS materia_id,
                    m.nombre AS materia_nombre,
                    sm.num_reactivos,
                    sm.peso_porcentaje
                FROM public.seccion_materias sm
                INNER JOIN public.secciones_teoricas st ON st.id = sm.seccion_id
                INNER JOIN public.materias m ON m.id = sm.materia_id
                WHERE st.examen_id = %s
                ORDER BY st.orden ASC, sm.num_reactivos DESC, m.nombre ASC
                """,
                (examen_id,),
            )
            materias_por_seccion: dict[UUID, list[SeccionMateriaOut]] = {}
            for mrow in cur.fetchall():
                materias_por_seccion.setdefault(mrow[0], []).append(
                    SeccionMateriaOut(
                        materia_id=mrow[1],
                        materia_nombre=mrow[2],
                        num_reactivos=int(mrow[3]),
                        peso_porcentaje=float(mrow[4]),
                    )
                )

            cur.execute(
                """
                SELECT id, nombre, descripcion, obligatorio
                FROM public.componentes_practicos
                WHERE examen_id = %s
                ORDER BY orden ASC, nombre ASC
                """,
                (examen_id,),
            )
            practicos = [
                ComponentePracticoOut(
                    id=prow[0],
                    nombre=prow[1],
                    descripcion=prow[2],
                    obligatorio=bool(prow[3]),
                )
                for prow in cur.fetchall()
            ]

        secciones = [
            SeccionTeoricaOut(
                id=srow[0],
                nombre=srow[1],
                orden=int(srow[2]),
                materias=materias_por_seccion.get(srow[0], []),
            )
            for srow in secciones_rows
        ]

        return ExamenDetalleOut(
            id=exam_row[0],
            nombre=exam_row[1],
            institucion_nombre=exam_row[2],
            area_nombre=exam_row[3],
            carrera_nombre=exam_row[4],
            num_incisos=int(exam_row[5]),
            duracion_minutos=int(exam_row[6]),
            total_reactivos=int(exam_row[7]),
            reglas_ponderacion=dict(exam_row[8] or {}),
            secciones_teoricas=secciones,
            componentes_practicos=practicos,
        )

    def list_materias_taxonomia(self) -> list[MateriaTaxonomiaOut]:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, slug, nombre
                FROM public.materias
                ORDER BY nombre ASC
                """
            )
            materias_rows = cur.fetchall()

            cur.execute(
                """
                SELECT DISTINCT sm.materia_id, e.nombre
                FROM public.seccion_materias sm
                INNER JOIN public.secciones_teoricas st ON st.id = sm.seccion_id
                INNER JOIN public.examenes_admision e ON e.id = st.examen_id
                ORDER BY e.nombre ASC
                """
            )
            examenes_por_materia: dict[UUID, list[str]] = {}
            for erow in cur.fetchall():
                examenes_por_materia.setdefault(erow[0], []).append(erow[1])

            cur.execute(
                """
                SELECT id, materia_id, slug, nombre
                FROM public.temas
                ORDER BY orden ASC, nombre ASC
                """
            )
            temas_rows = cur.fetchall()

            cur.execute(
                """
                SELECT tema_id, prerrequisito_id
                FROM public.tema_prerrequisitos
                """
            )
            prereqs_por_tema: dict[UUID, list[str]] = {}
            for prow in cur.fetchall():
                prereqs_por_tema.setdefault(prow[0], []).append(str(prow[1]))

        temas_por_materia: dict[UUID, list[TemaTaxonomiaOut]] = {}
        for trow in temas_rows:
            temas_por_materia.setdefault(trow[1], []).append(
                TemaTaxonomiaOut(
                    id=trow[0],
                    slug=trow[2],
                    nombre=trow[3],
                    prerrequisito_ids=prereqs_por_tema.get(trow[0], []),
                )
            )

        return [
            MateriaTaxonomiaOut(
                id=mrow[0],
                slug=mrow[1],
                nombre=mrow[2],
                examenes_que_la_comparten=examenes_por_materia.get(mrow[0], []),
                temas=temas_por_materia.get(mrow[0], []),
            )
            for mrow in materias_rows
        ]

    def close(self) -> None:
        self._pool.close()
