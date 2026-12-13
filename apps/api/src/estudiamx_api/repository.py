from __future__ import annotations

from typing import Protocol
from uuid import UUID

import psycopg
from psycopg_pool import ConnectionPool

from estudiamx_api.schemas import (
    AreaDivisionOut,
    AspiranteProfile,
    AspiranteUpdate,
    AutopercepcionOut,
    CarreraOut,
    ComponentePracticoOut,
    DatabaseHealthStatus,
    DisponibilidadOut,
    EntrevistaResponse,
    EntrevistaUpsertRequest,
    ExamenDetalleOut,
    InstitucionOut,
    MateriaTaxonomiaOut,
    ObjetivoAdmisionOut,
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

    def get_entrevista(self, aspirante_id: UUID) -> EntrevistaResponse: ...

    def upsert_entrevista(
        self,
        aspirante_id: UUID,
        email: str,
        payload: EntrevistaUpsertRequest,
        default_nombre: str | None = None,
    ) -> EntrevistaResponse: ...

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

    def get_entrevista(self, _aspirante_id: UUID) -> EntrevistaResponse:
        return EntrevistaResponse()

    def upsert_entrevista(
        self,
        aspirante_id: UUID,
        email: str,
        payload: EntrevistaUpsertRequest,
        default_nombre: str | None = None,
    ) -> EntrevistaResponse:
        profile = self.get_or_create_aspirante(aspirante_id, email, default_nombre)
        self._aspirantes[aspirante_id] = profile.model_copy(update={"entrevista_completada": True})
        return EntrevistaResponse(
            completada=True,
            cuota_practica_semanal_min=payload.cuota_practica_semanal_min,
            promedio_bachillerato=payload.promedio_bachillerato,
            contexto_abierto=payload.contexto_abierto,
        )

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

    def _is_entrevista_completada(self, cur: psycopg.Cursor, aspirante_id: UUID) -> bool:
        cur.execute("SELECT to_regclass('public.entrevista_inicial')")
        exists_row = cur.fetchone()
        if not exists_row or exists_row[0] is None:
            return False
        cur.execute(
            "SELECT completada FROM public.entrevista_inicial WHERE aspirante_id = %s",
            (aspirante_id,),
        )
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
                entrevista_completada = self._is_entrevista_completada(cur, aspirante_id)
            conn.commit()

        assert row is not None
        return AspiranteProfile(
            aspirante_id=row[0],
            email=row[1].lower(),
            nombre=row[2],
            tema_preferido=row[3],
            rol="aspirante",
            entrevista_completada=entrevista_completada,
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
                entrevista_completada = self._is_entrevista_completada(cur, aspirante_id)
            conn.commit()

        assert row is not None
        return AspiranteProfile(
            aspirante_id=row[0],
            email=row[1].lower(),
            nombre=row[2],
            tema_preferido=row[3],
            rol="aspirante",
            entrevista_completada=entrevista_completada,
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

    def _load_entrevista(self, cur: psycopg.Cursor, aspirante_id: UUID) -> EntrevistaResponse:
        cur.execute(
            """
            SELECT completada, cuota_practica_semanal_min, promedio_bachillerato, contexto_abierto
            FROM public.entrevista_inicial
            WHERE aspirante_id = %s
            """,
            (aspirante_id,),
        )
        ent_row = cur.fetchone()

        cur.execute(
            """
            SELECT
                o.id,
                o.carrera_id,
                c.nombre AS carrera_nombre,
                i.nombre AS institucion_nombre,
                a.nombre AS area_nombre,
                o.prioridad,
                o.estado,
                o.ventana_inicio,
                o.ventana_fin,
                o.fecha_examen_estimada,
                EXISTS (
                    SELECT 1
                    FROM public.componentes_practicos cp
                    WHERE cp.examen_id = c.examen_id
                ) AS tiene_practicos
            FROM public.objetivos_admision o
            INNER JOIN public.carreras c ON c.id = o.carrera_id
            INNER JOIN public.areas_divisiones a ON a.id = c.area_id
            INNER JOIN public.instituciones i ON i.id = a.institucion_id
            WHERE o.aspirante_id = %s
            ORDER BY
                CASE o.prioridad WHEN 'principal' THEN 0 ELSE 1 END,
                o.created_at ASC
            """,
            (aspirante_id,),
        )
        obj_rows = cur.fetchall()
        objetivos = [
            ObjetivoAdmisionOut(
                id=row[0],
                carrera_id=row[1],
                carrera_nombre=row[2],
                institucion_nombre=row[3],
                area_nombre=row[4],
                prioridad=row[5],
                estado=row[6],
                ventana_inicio=row[7],
                ventana_fin=row[8],
                fecha_examen_estimada=row[9],
            )
            for row in obj_rows
        ]
        tiene_practicos = any(bool(row[10]) and row[6] == "activo" for row in obj_rows)

        cur.execute(
            """
            SELECT dia_semana, tipo_ranura, duracion_minutos, cantidad_ranuras
            FROM public.disponibilidad_semanal
            WHERE aspirante_id = %s
            ORDER BY dia_semana ASC, tipo_ranura ASC
            """,
            (aspirante_id,),
        )
        disponibilidad = [
            DisponibilidadOut(
                dia_semana=int(row[0]),
                tipo_ranura=row[1],
                duracion_minutos=int(row[2]),
                cantidad_ranuras=int(row[3]),
            )
            for row in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT ap.materia_id, m.nombre, ap.nivel
            FROM public.autopercepcion_materias ap
            INNER JOIN public.materias m ON m.id = ap.materia_id
            WHERE ap.aspirante_id = %s
            ORDER BY m.nombre ASC
            """,
            (aspirante_id,),
        )
        autopercepcion = [
            AutopercepcionOut(
                materia_id=row[0],
                materia_nombre=row[1],
                nivel=row[2],
            )
            for row in cur.fetchall()
        ]

        return EntrevistaResponse(
            completada=bool(ent_row[0]) if ent_row else False,
            cuota_practica_semanal_min=int(ent_row[1]) if ent_row else 0,
            promedio_bachillerato=(
                float(ent_row[2]) if ent_row and ent_row[2] is not None else None
            ),
            contexto_abierto=ent_row[3] if ent_row else None,
            tiene_componentes_practicos=tiene_practicos,
            objetivos=objetivos,
            disponibilidad=disponibilidad,
            autopercepcion=autopercepcion,
        )

    def get_entrevista(self, aspirante_id: UUID) -> EntrevistaResponse:
        with self._pool.connection() as conn, conn.cursor() as cur:
            return self._load_entrevista(cur, aspirante_id)

    def upsert_entrevista(
        self,
        aspirante_id: UUID,
        email: str,
        payload: EntrevistaUpsertRequest,
        default_nombre: str | None = None,
    ) -> EntrevistaResponse:
        normalized = email.strip().lower()
        # Deduplicación canónica de materias compartidas (último valor gana)
        dedup_auto: dict[UUID, str] = {
            item.materia_id: item.nivel for item in payload.autopercepcion
        }
        # Deduplicación de ranuras por (dia_semana, tipo_ranura)
        dedup_disp: dict[tuple[int, str], tuple[int, int]] = {
            (d.dia_semana, d.tipo_ranura): (d.duracion_minutos, d.cantidad_ranuras)
            for d in payload.disponibilidad
        }

        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                # Asegurar fila base del Aspirante
                cur.execute(
                    """
                    INSERT INTO public.aspirantes (id, email, nombre)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (id) DO UPDATE
                        SET email = EXCLUDED.email
                    """,
                    (aspirante_id, normalized, default_nombre),
                )

                cur.execute(
                    """
                    INSERT INTO public.entrevista_inicial (
                        aspirante_id,
                        completada,
                        cuota_practica_semanal_min,
                        promedio_bachillerato,
                        contexto_abierto,
                        completada_at
                    )
                    VALUES (%s, true, %s, %s, %s, now())
                    ON CONFLICT (aspirante_id) DO UPDATE SET
                        completada = true,
                        cuota_practica_semanal_min = EXCLUDED.cuota_practica_semanal_min,
                        promedio_bachillerato = EXCLUDED.promedio_bachillerato,
                        contexto_abierto = EXCLUDED.contexto_abierto,
                        completada_at = COALESCE(public.entrevista_inicial.completada_at, now()),
                        updated_at = now()
                    """,
                    (
                        aspirante_id,
                        payload.cuota_practica_semanal_min,
                        payload.promedio_bachillerato,
                        payload.contexto_abierto,
                    ),
                )

                # Upsert objetivos preservando ID y created_at de objetivos existentes
                submitted_carrera_ids = [obj.carrera_id for obj in payload.objetivos]
                cur.execute(
                    """
                    DELETE FROM public.objetivos_admision
                    WHERE aspirante_id = %s
                      AND NOT (carrera_id = ANY(%s::uuid[]))
                    """,
                    (aspirante_id, submitted_carrera_ids),
                )
                for obj in payload.objetivos:
                    cur.execute(
                        """
                        INSERT INTO public.objetivos_admision (
                            aspirante_id,
                            carrera_id,
                            prioridad,
                            estado,
                            ventana_inicio,
                            ventana_fin,
                            fecha_examen_estimada
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (aspirante_id, carrera_id) DO UPDATE SET
                            prioridad = EXCLUDED.prioridad,
                            estado = EXCLUDED.estado,
                            ventana_inicio = EXCLUDED.ventana_inicio,
                            ventana_fin = EXCLUDED.ventana_fin,
                            fecha_examen_estimada = EXCLUDED.fecha_examen_estimada,
                            updated_at = now()
                        """,
                        (
                            aspirante_id,
                            obj.carrera_id,
                            obj.prioridad,
                            obj.estado,
                            obj.ventana_inicio,
                            obj.ventana_fin,
                            obj.fecha_examen_estimada,
                        ),
                    )

                # Sincronizar disponibilidad semanal del aspirante
                cur.execute(
                    "DELETE FROM public.disponibilidad_semanal WHERE aspirante_id = %s",
                    (aspirante_id,),
                )
                for (dia, tipo), (duracion, cantidad) in dedup_disp.items():
                    cur.execute(
                        """
                        INSERT INTO public.disponibilidad_semanal (
                            aspirante_id, dia_semana, tipo_ranura, duracion_minutos, cantidad_ranuras
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (aspirante_id, dia, tipo, duracion, cantidad),
                    )

                # Upsert autopercepción canónica deduplicada (no borra materias previas no enviadas)
                for materia_id, nivel in dedup_auto.items():
                    cur.execute(
                        """
                        INSERT INTO public.autopercepcion_materias (aspirante_id, materia_id, nivel)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (aspirante_id, materia_id) DO UPDATE SET
                            nivel = EXCLUDED.nivel,
                            updated_at = now()
                        """,
                        (aspirante_id, materia_id, nivel),
                    )

                result = self._load_entrevista(cur, aspirante_id)
            conn.commit()
        return result

    def close(self) -> None:
        self._pool.close()
