from __future__ import annotations

import math
from datetime import date, timedelta
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from estudiamx_api.diagnostico import calcular_dominio_tema, evaluar_brecha_objetivo
from estudiamx_api.practica import seleccionar_reactivos_sin_repeticion
from estudiamx_api.schemas import (
    AntiDeudaResponse,
    BloqueEstudioOut,
    CalendarioSemanalOut,
    CompletarBloqueRequest,
    CompletarBloqueResponse,
    CompletarDiagnosticoRequest,
    CompletarDiagnosticoResponse,
    CrearPuntoControlRequest,
    DiagnosticoResumenResponse,
    IniciarDiagnosticoResponse,
    MateriaDiagnosticoOut,
    MoverBloqueRequest,
    OpcionDiagnosticoOut,
    PlanConCalendarioResponse,
    PresentarObjetivoResponse,
    PuntoControlOut,
    ReactivoDiagnosticoOut,
    RecalcularPausaResponse,
    ReporteObjetivoOut,
    ResolverPuntoControlRequest,
    ResolverPuntoControlResponse,
    SesionEstudioOut,
    SesionLibreRequest,
    SesionLibreResponse,
    TemaDiagnosticoResultadoOut,
    parse_guia_practica,
)

_BLOQUE_SELECT_FROM = """
    SELECT
        b.id, b.fecha, b.dia_semana, b.orden, b.tipo, b.protegido, b.duracion_minutos,
        b.estado, b.objetivo_id, b.materia_id, b.tema_id, b.componente_practico_id,
        b.titulo, b.subtitulo,
        cp.descripcion AS componente_practico_descripcion,
        cp.guia_practica AS guia_practica
    FROM public.bloques_estudio b
    LEFT JOIN public.componentes_practicos cp ON cp.id = b.componente_practico_id
"""


def _row_to_bloque(row: tuple) -> BloqueEstudioOut:
    cp_desc = row[14] if row[14] and str(row[14]).strip() else None
    guia = parse_guia_practica(row[15])
    return BloqueEstudioOut(
        id=row[0],
        fecha=row[1],
        dia_semana=int(row[2]),
        orden=int(row[3]),
        tipo=row[4],
        protegido=bool(row[5]),
        duracion_minutos=int(row[6]),
        estado=row[7],
        objetivo_id=row[8],
        materia_id=row[9],
        tema_id=row[10],
        componente_practico_id=row[11],
        titulo=row[12],
        subtitulo=row[13],
        componente_practico_descripcion=cp_desc,
        guia_practica=guia,
    )


def _row_to_sesion(row: tuple) -> SesionEstudioOut:
    return SesionEstudioOut(
        id=row[0],
        bloque_id=row[1],
        tema_id=row[2],
        componente_practico_id=row[3],
        tipo=row[4],
        duracion_real_minutos=int(row[5]),
        notas=row[6],
        completada_at=row[7],
    )


class PostgresStudyOpsMixin:
    """Operaciones de Calendario diario (Ticket 06) y Diagnóstico/Puntos de control (Ticket 08)."""

    _pool: ConnectionPool

    def _load_bloque_by_id(self, cur: psycopg.Cursor, bloque_id: UUID) -> BloqueEstudioOut | None:
        cur.execute(
            f"{_BLOQUE_SELECT_FROM} WHERE b.id = %s",
            (bloque_id,),
        )
        row = cur.fetchone()
        return _row_to_bloque(row) if row is not None else None

    def _load_calendario_by_id(self, cur: psycopg.Cursor, cal_id: UUID) -> CalendarioSemanalOut:
        cur.execute(
            "SELECT id, semana_inicio, resumen_ajuste FROM public.calendarios_semanales WHERE id = %s",
            (cal_id,),
        )
        cal_row = cur.fetchone()
        assert cal_row is not None
        cur.execute(
            f"""
            {_BLOQUE_SELECT_FROM}
            WHERE b.calendario_id = %s
            ORDER BY b.fecha ASC, b.orden ASC
            """,
            (cal_id,),
        )
        return CalendarioSemanalOut(
            id=cal_row[0],
            semana_inicio=cal_row[1],
            resumen_ajuste=cal_row[2],
            bloques=[_row_to_bloque(r) for r in cur.fetchall()],
        )

    # -----------------------------------------------------------------------
    # Ticket 06: Calendario diario, sesiones, anti-deuda y cierre de objetivos
    # -----------------------------------------------------------------------
    def mover_bloque(
        self, aspirante_id: UUID, bloque_id: UUID, req: MoverBloqueRequest
    ) -> CalendarioSemanalOut | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, calendario_id, fecha, dia_semana, orden
                    FROM public.bloques_estudio
                    WHERE id = %s AND aspirante_id = %s
                    """,
                    (bloque_id, aspirante_id),
                )
                src = cur.fetchone()
                if src is None:
                    return None
                cal_id, src_fecha, src_dia, src_orden = src[1], src[2], int(src[3]), int(src[4])

                if req.intercambiar_con_bloque_id is not None:
                    cur.execute(
                        """
                        SELECT id, fecha, dia_semana, orden
                        FROM public.bloques_estudio
                        WHERE id = %s AND aspirante_id = %s AND calendario_id = %s
                        """,
                        (req.intercambiar_con_bloque_id, aspirante_id, cal_id),
                    )
                    dst = cur.fetchone()
                    if dst is None:
                        return None
                    cur.execute(
                        """
                        UPDATE public.bloques_estudio
                        SET fecha = %s, dia_semana = %s, orden = %s, updated_at = now()
                        WHERE id = %s
                        """,
                        (dst[1], int(dst[2]), int(dst[3]), bloque_id),
                    )
                    cur.execute(
                        """
                        UPDATE public.bloques_estudio
                        SET fecha = %s, dia_semana = %s, orden = %s, updated_at = now()
                        WHERE id = %s
                        """,
                        (src_fecha, src_dia, src_orden, dst[0]),
                    )
                else:
                    cur.execute(
                        """
                        SELECT COALESCE(MAX(orden), -1) + 1
                        FROM public.bloques_estudio
                        WHERE calendario_id = %s AND fecha = %s
                        """,
                        (cal_id, req.fecha_destino),
                    )
                    next_orden = int(cur.fetchone()[0])
                    cur.execute(
                        """
                        UPDATE public.bloques_estudio
                        SET fecha = %s, dia_semana = %s, orden = %s, updated_at = now()
                        WHERE id = %s
                        """,
                        (req.fecha_destino, req.dia_semana_destino, next_orden, bloque_id),
                    )

                calendario = self._load_calendario_by_id(cur, cal_id)
            conn.commit()
        return calendario

    def completar_bloque(
        self, aspirante_id: UUID, bloque_id: UUID, req: CompletarBloqueRequest
    ) -> CompletarBloqueResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.bloques_estudio
                    SET estado = 'completado', updated_at = now()
                    WHERE id = %s AND aspirante_id = %s
                    RETURNING id
                    """,
                    (bloque_id, aspirante_id),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                bloque = self._load_bloque_by_id(cur, row[0])
                assert bloque is not None

                tipo_sesion = (
                    "componente_practico"
                    if bloque.tipo == "componente_practico"
                    else "repaso_errores"
                    if bloque.tipo == "repaso_errores"
                    else "practica"
                )
                duracion = req.duracion_real_minutos or bloque.duracion_minutos
                cur.execute(
                    """
                    INSERT INTO public.sesiones_estudio (
                        aspirante_id, bloque_id, tema_id, componente_practico_id,
                        tipo, duracion_real_minutos, notas
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING
                        id, bloque_id, tema_id, componente_practico_id,
                        tipo, duracion_real_minutos, notas, completada_at
                    """,
                    (
                        aspirante_id,
                        bloque.id,
                        bloque.tema_id,
                        bloque.componente_practico_id,
                        tipo_sesion,
                        duracion,
                        req.notas,
                    ),
                )
                sesion = _row_to_sesion(cur.fetchone())
            conn.commit()
        return CompletarBloqueResponse(bloque=bloque, sesion=sesion)

    def registrar_sesion_libre(
        self, aspirante_id: UUID, req: SesionLibreRequest
    ) -> SesionLibreResponse:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                bloque_marcado: BloqueEstudioOut | None = None
                bloque_sugerido: BloqueEstudioOut | None = None

                if req.marcar_bloque_id is not None:
                    cur.execute(
                        """
                        UPDATE public.bloques_estudio
                        SET estado = 'completado', updated_at = now()
                        WHERE id = %s AND aspirante_id = %s
                        RETURNING id
                        """,
                        (req.marcar_bloque_id, aspirante_id),
                    )
                    mrow = cur.fetchone()
                    if mrow is not None:
                        bloque_marcado = self._load_bloque_by_id(cur, mrow[0])
                else:
                    cur.execute(
                        f"""
                        {_BLOQUE_SELECT_FROM}
                        INNER JOIN public.calendarios_semanales c ON c.id = b.calendario_id
                        WHERE b.aspirante_id = %s
                          AND b.tema_id = %s
                          AND b.estado = 'planeado'
                        ORDER BY c.semana_inicio DESC, b.fecha ASC, b.orden ASC
                        LIMIT 1
                        """,
                        (aspirante_id, req.tema_id),
                    )
                    srow = cur.fetchone()
                    if srow is not None:
                        bloque_sugerido = _row_to_bloque(srow)

                cur.execute(
                    """
                    INSERT INTO public.sesiones_estudio (
                        aspirante_id, bloque_id, tema_id, tipo, duracion_real_minutos
                    )
                    VALUES (%s, %s, %s, 'libre', %s)
                    RETURNING
                        id, bloque_id, tema_id, componente_practico_id,
                        tipo, duracion_real_minutos, notas, completada_at
                    """,
                    (
                        aspirante_id,
                        bloque_marcado.id if bloque_marcado else None,
                        req.tema_id,
                        req.duracion_real_minutos,
                    ),
                )
                sesion = _row_to_sesion(cur.fetchone())
            conn.commit()
        return SesionLibreResponse(
            sesion=sesion,
            bloque_coincidente_sugerido=bloque_sugerido,
            bloque_marcado=bloque_marcado,
        )

    def aplicar_anti_deuda(
        self, aspirante_id: UUID, *, fecha_referencia: date | None = None
    ) -> AntiDeudaResponse | None:
        ref = fecha_referencia or date.today()
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, semana_inicio
                    FROM public.calendarios_semanales
                    WHERE aspirante_id = %s
                    ORDER BY semana_inicio DESC
                    LIMIT 1
                    """,
                    (aspirante_id,),
                )
                cal_row = cur.fetchone()
                if cal_row is None:
                    return None
                cal_id, semana_inicio = cal_row[0], cal_row[1]

                cur.execute(
                    """
                    UPDATE public.bloques_estudio
                    SET estado = 'omitido', updated_at = now()
                    WHERE aspirante_id = %s
                      AND estado = 'planeado'
                      AND fecha < %s
                    """,
                    (aspirante_id, ref),
                )
                bloques_omitidos = cur.rowcount

                cur.execute(
                    """
                    SELECT MAX(completada_at::date)
                    FROM public.sesiones_estudio
                    WHERE aspirante_id = %s
                    """,
                    (aspirante_id,),
                )
                last_act_row = cur.fetchone()
                last_activity: date = (
                    last_act_row[0] if last_act_row and last_act_row[0] is not None else semana_inicio
                )
                dias_sin_actividad = max(0, (ref - last_activity).days)
                pausa_larga = dias_sin_actividad >= 7

                lunes_ref = ref - timedelta(days=ref.weekday())
                if semana_inicio < lunes_ref:
                    cur.execute("SELECT to_regclass('public.reajustes_plan')")
                    has_reajustes = cur.fetchone()
                    if has_reajustes and has_reajustes[0] is not None:
                        cur.execute(
                            "SELECT pg_advisory_xact_lock(hashtext('reajustes:' || %s::text))",
                            (aspirante_id,),
                        )
                        micro = self._micro_ajuste_in_tx(cur, aspirante_id, hoy=ref)  # type: ignore[attr-defined]
                        calendario = (
                            micro.calendario
                            if micro is not None and micro.calendario is not None
                            else self._load_calendario_by_id(cur, cal_id)
                        )
                    else:
                        plan_gen = self._calcular_plan_in_tx(cur, aspirante_id, hoy=ref)  # type: ignore[attr-defined]
                        if plan_gen is not None:
                            cur.execute(
                                """
                                SELECT id
                                FROM public.planes_estudio
                                WHERE aspirante_id = %s AND estado <> 'archivado'
                                ORDER BY created_at DESC
                                LIMIT 1
                                """,
                                (aspirante_id,),
                            )
                            prow = cur.fetchone()
                            if prow is not None:
                                self._reescribir_semana_in_tx(  # type: ignore[attr-defined]
                                    cur,
                                    aspirante_id,
                                    prow[0],
                                    plan_gen,
                                    resumen=plan_gen.resumen_ajuste,
                                )
                                recargado = self._load_plan_y_calendario(cur, aspirante_id)  # type: ignore[attr-defined]
                                calendario = (
                                    recargado.calendario
                                    if recargado is not None
                                    else self._load_calendario_by_id(cur, cal_id)
                                )
                            else:
                                calendario = self._load_calendario_by_id(cur, cal_id)
                        else:
                            calendario = self._load_calendario_by_id(cur, cal_id)
                else:
                    calendario = self._load_calendario_by_id(cur, cal_id)
            conn.commit()

        return AntiDeudaResponse(
            bloques_omitidos=bloques_omitidos,
            pausa_larga_detectada=pausa_larga,
            dias_sin_actividad=dias_sin_actividad,
            calendario=calendario,
        )

    def recalcular_tras_pausa(
        self, aspirante_id: UUID, *, fecha_referencia: date | None = None
    ) -> RecalcularPausaResponse | None:
        ref = fecha_referencia or date.today()
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                res: PlanConCalendarioResponse | None = self._generate_and_save_plan_in_tx(  # type: ignore[attr-defined]
                    cur, aspirante_id, hoy=ref, arranque_ligero=True
                )
            conn.commit()
        if res is None:
            return None
        return RecalcularPausaResponse(
            plan=res.plan,
            calendario=res.calendario,
            arranque_ligero=True,
        )

    def presentar_objetivo(
        self, aspirante_id: UUID, objetivo_id: UUID
    ) -> PresentarObjetivoResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.objetivos_admision
                    SET estado = 'presentado', updated_at = now()
                    WHERE id = %s AND aspirante_id = %s
                    RETURNING id
                    """,
                    (objetivo_id, aspirante_id),
                )
                if cur.fetchone() is None:
                    return None

                regenerated: PlanConCalendarioResponse | None = self._generate_and_save_plan_in_tx(  # type: ignore[attr-defined]
                    cur, aspirante_id, hoy=date.today()
                )
                entrevista = self._load_entrevista(cur, aspirante_id)  # type: ignore[attr-defined]
            conn.commit()

        return PresentarObjetivoResponse(
            plan=regenerated.plan if regenerated else None,
            calendario=regenerated.calendario if regenerated else None,
            objetivos=entrevista.objetivos,
        )

    # -----------------------------------------------------------------------
    # Ticket 08: Diagnóstico fraccionado, reporte honesto y Puntos de control
    # -----------------------------------------------------------------------
    def _load_puntos_control(self, cur: psycopg.Cursor, aspirante_id: UUID) -> list[PuntoControlOut]:
        cur.execute(
            """
            SELECT
                pc.id, pc.objetivo_id, c.nombre, i.nombre_corto,
                pc.fecha_programada, pc.estado, pc.decision,
                pc.resumen_evidencia, pc.resuelto_at
            FROM public.puntos_control pc
            INNER JOIN public.objetivos_admision o ON o.id = pc.objetivo_id
            INNER JOIN public.carreras c ON c.id = o.carrera_id
            INNER JOIN public.areas_divisiones a ON a.id = c.area_id
            INNER JOIN public.instituciones i ON i.id = a.institucion_id
            WHERE pc.aspirante_id = %s
            ORDER BY pc.fecha_programada ASC, pc.created_at DESC
            """,
            (aspirante_id,),
        )
        return [
            PuntoControlOut(
                id=r[0],
                objetivo_id=r[1],
                carrera_nombre=r[2],
                institucion_nombre=r[3],
                fecha_programada=r[4],
                estado=r[5],
                decision=r[6],
                resumen_evidencia=dict(r[7] or {}),
                resuelto_at=r[8],
            )
            for r in cur.fetchall()
        ]

    def _build_reportes_objetivos(
        self,
        cur: psycopg.Cursor,
        aspirante_id: UUID,
        puntos_control: list[PuntoControlOut],
        *,
        hoy: date,
    ) -> list[ReporteObjetivoOut]:
        cur.execute(
            """
            SELECT
                o.id, c.nombre, i.nombre_corto, o.prioridad,
                COALESCE(o.fecha_examen_estimada, o.ventana_inicio) AS fecha_examen,
                c.examen_id
            FROM public.objetivos_admision o
            INNER JOIN public.carreras c ON c.id = o.carrera_id
            INNER JOIN public.areas_divisiones a ON a.id = c.area_id
            INNER JOIN public.instituciones i ON i.id = a.institucion_id
            WHERE o.aspirante_id = %s AND o.estado = 'activo'
            ORDER BY CASE o.prioridad WHEN 'principal' THEN 0 ELSE 1 END, o.created_at ASC
            """,
            (aspirante_id,),
        )
        obj_rows = cur.fetchall()

        pc_by_obj = {pc.objetivo_id: pc for pc in puntos_control if pc.estado == "pendiente"}

        reportes: list[ReporteObjetivoOut] = []
        for obj_id, carrera_nombre, inst_nombre, prioridad, fecha_examen, examen_id in obj_rows:
            cur.execute(
                """
                SELECT DISTINCT sm.materia_id
                FROM public.secciones_teoricas st
                INNER JOIN public.seccion_materias sm ON sm.seccion_id = st.id
                WHERE st.examen_id = %s
                  AND EXISTS (
                      SELECT 1
                      FROM public.temas t
                      INNER JOIN public.reactivos r ON r.tema_id = t.id
                      WHERE t.materia_id = sm.materia_id AND r.estado = 'publicado'
                  )
                """,
                (examen_id,),
            )
            mat_ids = [r[0] for r in cur.fetchall()]
            if not mat_ids:
                continue

            cur.execute(
                """
                SELECT DISTINCT materia_id
                FROM public.diagnostico_bloques
                WHERE aspirante_id = %s AND estado = 'completado' AND materia_id = ANY(%s::uuid[])
                """,
                (aspirante_id, mat_ids),
            )
            completed_mats = {r[0] for r in cur.fetchall()}
            completo = len(completed_mats) >= len(mat_ids)

            cur.execute(
                """
                SELECT AVG(dt.nivel_dominio)
                FROM public.dominio_temas dt
                INNER JOIN public.temas t ON t.id = dt.tema_id
                WHERE dt.aspirante_id = %s AND t.materia_id = ANY(%s::uuid[])
                """,
                (aspirante_id, mat_ids),
            )
            avg_row = cur.fetchone()
            dominio_prom = round(float(avg_row[0]), 3) if avg_row and avg_row[0] is not None else 0.0
            fecha_ex = fecha_examen or (hoy + timedelta(weeks=20))
            semanas_restantes = max(1, math.ceil((fecha_ex - hoy).days / 7))

            eval_brecha = evaluar_brecha_objetivo(
                carrera_nombre=carrera_nombre,
                institucion_nombre=inst_nombre,
                dominio_promedio=dominio_prom,
                semanas_restantes=semanas_restantes,
                es_principal=(prioridad == "principal"),
                hoy=hoy,
            )
            reportes.append(
                ReporteObjetivoOut(
                    objetivo_id=obj_id,
                    carrera_nombre=carrera_nombre,
                    institucion_nombre=inst_nombre,
                    completo=completo,
                    brecha_critica=eval_brecha.brecha_critica,
                    dominio_promedio=dominio_prom,
                    semanas_restantes=semanas_restantes,
                    resumen_honesto=eval_brecha.resumen_honesto,
                    punto_control_sugerido_fecha=eval_brecha.punto_control_sugerido_fecha,
                    punto_control=pc_by_obj.get(obj_id),
                )
            )
        return reportes

    def get_diagnostico_resumen(self, aspirante_id: UUID) -> DiagnosticoResumenResponse:
        with self._pool.connection() as conn, conn.cursor() as cur:
            # Materias canónicas deduplicadas relevantes para objetivos activos (o con reactivos)
            cur.execute(
                """
                SELECT DISTINCT m.id, m.nombre
                FROM public.objetivos_admision o
                INNER JOIN public.carreras c ON c.id = o.carrera_id
                INNER JOIN public.secciones_teoricas st ON st.examen_id = c.examen_id
                INNER JOIN public.seccion_materias sm ON sm.seccion_id = st.id
                INNER JOIN public.materias m ON m.id = sm.materia_id
                WHERE o.aspirante_id = %s AND o.estado = 'activo'
                ORDER BY m.nombre ASC
                """,
                (aspirante_id,),
            )
            mat_rows = cur.fetchall()
            if not mat_rows:
                cur.execute(
                    """
                    SELECT DISTINCT m.id, m.nombre
                    FROM public.materias m
                    INNER JOIN public.temas t ON t.materia_id = m.id
                    INNER JOIN public.reactivos r ON r.tema_id = t.id
                    WHERE r.estado = 'publicado'
                    ORDER BY m.nombre ASC
                    """
                )
                mat_rows = cur.fetchall()

            materias_out: list[MateriaDiagnosticoOut] = []
            for mat_id, mat_nombre in mat_rows:
                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM public.reactivos r
                    INNER JOIN public.temas t ON t.id = r.tema_id
                    WHERE t.materia_id = %s AND r.estado = 'publicado'
                    """,
                    (mat_id,),
                )
                reactivos_disp = int(cur.fetchone()[0])
                if reactivos_disp == 0:
                    continue

                cur.execute(
                    """
                    SELECT DISTINCT e.nombre
                    FROM public.seccion_materias sm
                    INNER JOIN public.secciones_teoricas st ON st.id = sm.seccion_id
                    INNER JOIN public.examenes_admision e ON e.id = st.examen_id
                    WHERE sm.materia_id = %s
                    ORDER BY e.nombre ASC
                    """,
                    (mat_id,),
                )
                examenes = [r[0] for r in cur.fetchall()]

                cur.execute(
                    """
                    SELECT id, estado
                    FROM public.diagnostico_bloques
                    WHERE aspirante_id = %s AND materia_id = %s
                    ORDER BY iniciado_at DESC
                    LIMIT 1
                    """,
                    (aspirante_id, mat_id),
                )
                blk = cur.fetchone()
                estado_mat = blk[1] if blk else "pendiente"
                ultimo_bloque_id = blk[0] if blk else None

                cur.execute(
                    """
                    SELECT AVG(dt.nivel_dominio)
                    FROM public.dominio_temas dt
                    INNER JOIN public.temas t ON t.id = dt.tema_id
                    WHERE dt.aspirante_id = %s AND t.materia_id = %s
                    """,
                    (aspirante_id, mat_id),
                )
                dom_row = cur.fetchone()
                dom_avg = round(float(dom_row[0]), 3) if dom_row and dom_row[0] is not None else None

                materias_out.append(
                    MateriaDiagnosticoOut(
                        materia_id=mat_id,
                        materia_nombre=mat_nombre,
                        examenes_que_la_comparten=examenes,
                        estado=estado_mat,
                        reactivos_disponibles=reactivos_disp,
                        dominio_promedio=dom_avg,
                        ultimo_bloque_id=ultimo_bloque_id,
                    )
                )

            puntos_control = self._load_puntos_control(cur, aspirante_id)
            reportes = self._build_reportes_objetivos(
                cur, aspirante_id, puntos_control, hoy=date.today()
            )

        return DiagnosticoResumenResponse(
            materias=materias_out,
            reportes_objetivos=reportes,
            puntos_control=puntos_control,
        )

    def iniciar_diagnostico_materia(
        self, aspirante_id: UUID, materia_id: UUID
    ) -> IniciarDiagnosticoResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT nombre FROM public.materias WHERE id = %s", (materia_id,))
                mrow = cur.fetchone()
                if mrow is None:
                    return None
                materia_nombre = mrow[0]

                # Seleccionar hasta 10 reactivos publicados sin duplicados distribuidos entre temas
                cur.execute(
                    """
                    SELECT
                        r.id,
                        r.tema_id,
                        t.nombre AS tema_nombre,
                        e.nombre AS examen_nombre,
                        e.num_incisos,
                        r.enunciado_md,
                        r.estimulo_tipo,
                        r.estimulo_contenido,
                        r.opciones,
                        r.slug,
                        r.grupo_variacion_id,
                        r.es_variacion,
                        t.orden AS tema_orden
                    FROM public.reactivos r
                    INNER JOIN public.temas t ON t.id = r.tema_id
                    INNER JOIN public.examenes_admision e ON e.id = r.examen_referencia_id
                    WHERE t.materia_id = %s
                      AND r.estado = 'publicado'
                    ORDER BY r.es_variacion ASC, t.orden ASC, r.slug ASC
                    """,
                    (materia_id,),
                )
                rows = seleccionar_reactivos_sin_repeticion(
                    cur.fetchall(),
                    limite=10,
                    enunciado_of=lambda r: str(r[5]),
                    grupo_of=lambda r: r[10],
                    slug_of=lambda r: str(r[9]),
                    es_variacion_of=lambda r: bool(r[11]),
                    orden_secundario_of=lambda r: int(r[12]),
                )
                if not rows:
                    return None

                reactivo_ids = [str(r[0]) for r in rows]
                cur.execute(
                    """
                    INSERT INTO public.diagnostico_bloques (
                        aspirante_id, materia_id, estado, reactivo_ids, total
                    )
                    VALUES (%s, %s, 'en_curso', %s, %s)
                    RETURNING id
                    """,
                    (aspirante_id, materia_id, Jsonb(reactivo_ids), len(rows)),
                )
                bloque_id = cur.fetchone()[0]

                reactivos = [
                    ReactivoDiagnosticoOut(
                        id=r[0],
                        tema_id=r[1],
                        tema_nombre=r[2],
                        examen_referencia_nombre=r[3],
                        num_incisos=int(r[4]),
                        enunciado_md=r[5],
                        estimulo_tipo=r[6],
                        estimulo_contenido=r[7],
                        opciones=[
                            OpcionDiagnosticoOut(clave=opt["clave"], texto_md=opt["texto_md"])
                            for opt in (r[8] or [])
                        ],
                    )
                    for r in rows
                ]
            conn.commit()

        return IniciarDiagnosticoResponse(
            diagnostico_bloque_id=bloque_id,
            materia_id=materia_id,
            materia_nombre=materia_nombre,
            reactivos=reactivos,
        )

    def completar_diagnostico_bloque(
        self,
        aspirante_id: UUID,
        diagnostico_bloque_id: UUID,
        req: CompletarDiagnosticoRequest,
    ) -> CompletarDiagnosticoResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, materia_id
                    FROM public.diagnostico_bloques
                    WHERE id = %s AND aspirante_id = %s
                    """,
                    (diagnostico_bloque_id, aspirante_id),
                )
                blk = cur.fetchone()
                if blk is None:
                    return None

                reactivo_ids = [r.reactivo_id for r in req.respuestas]
                cur.execute(
                    """
                    SELECT r.id, r.tema_id, t.nombre, r.respuesta_correcta
                    FROM public.reactivos r
                    INNER JOIN public.temas t ON t.id = r.tema_id
                    WHERE r.id = ANY(%s::uuid[])
                    """,
                    (reactivo_ids,),
                )
                info_by_reactivo = {row[0]: (row[1], row[2], row[3]) for row in cur.fetchall()}

                total = 0
                aciertos = 0
                saltados = 0
                tiempo_total = 0
                tema_stats: dict[UUID, list[int]] = {}  # tema_id -> [aciertos, total]
                tema_names: dict[UUID, str] = {}

                for resp in req.respuestas:
                    info = info_by_reactivo.get(resp.reactivo_id)
                    if info is None:
                        continue
                    tema_id, tema_nombre, correcta = info
                    tema_names[tema_id] = tema_nombre
                    total += 1
                    tiempo_total += resp.tiempo_seg
                    is_saltado = resp.saltado or resp.opcion_elegida is None
                    es_correcta = (
                        not is_saltado
                        and resp.opcion_elegida is not None
                        and resp.opcion_elegida.strip().upper() == correcta.strip().upper()
                    )
                    if is_saltado:
                        saltados += 1
                    if es_correcta:
                        aciertos += 1

                    # Guardar intento SOLO en diagnostico_intentos (NUNCA en Cuaderno de errores)
                    cur.execute(
                        """
                        INSERT INTO public.diagnostico_intentos (
                            diagnostico_bloque_id, aspirante_id, reactivo_id, tema_id,
                            opcion_elegida, es_correcta, saltado, tiempo_seg
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            diagnostico_bloque_id,
                            aspirante_id,
                            resp.reactivo_id,
                            tema_id,
                            resp.opcion_elegida,
                            es_correcta,
                            is_saltado,
                            resp.tiempo_seg,
                        ),
                    )
                    st = tema_stats.setdefault(tema_id, [0, 0])
                    st[0] += 1 if es_correcta else 0
                    st[1] += 1

                resumen_temas: list[TemaDiagnosticoResultadoOut] = []
                for tema_id, (t_aciertos, t_total) in tema_stats.items():
                    cur.execute(
                        """
                        SELECT intentos_totales, aciertos_totales
                        FROM public.dominio_temas
                        WHERE aspirante_id = %s AND tema_id = %s
                        """,
                        (aspirante_id, tema_id),
                    )
                    prev = cur.fetchone()
                    new_intentos = (int(prev[0]) if prev else 0) + t_total
                    new_aciertos = (int(prev[1]) if prev else 0) + t_aciertos
                    dominio_nuevo = calcular_dominio_tema(new_aciertos, new_intentos)

                    cur.execute(
                        """
                        INSERT INTO public.dominio_temas (
                            aspirante_id, tema_id, nivel_dominio,
                            intentos_totales, aciertos_totales, ultimo_intento_at
                        )
                        VALUES (%s, %s, %s, %s, %s, now())
                        ON CONFLICT (aspirante_id, tema_id) DO UPDATE SET
                            nivel_dominio = EXCLUDED.nivel_dominio,
                            intentos_totales = EXCLUDED.intentos_totales,
                            aciertos_totales = EXCLUDED.aciertos_totales,
                            ultimo_intento_at = now(),
                            updated_at = now()
                        """,
                        (aspirante_id, tema_id, dominio_nuevo, new_intentos, new_aciertos),
                    )
                    resumen_temas.append(
                        TemaDiagnosticoResultadoOut(
                            tema_id=tema_id,
                            tema_nombre=tema_names[tema_id],
                            dominio_nuevo=dominio_nuevo,
                            aciertos=t_aciertos,
                            total=t_total,
                        )
                    )

                cur.execute(
                    """
                    UPDATE public.diagnostico_bloques
                    SET estado = 'completado',
                        aciertos = %s,
                        saltados = %s,
                        total = %s,
                        completado_at = now()
                    WHERE id = %s
                    """,
                    (aciertos, saltados, total, diagnostico_bloque_id),
                )

                # Recalibrar priorización de Temas en Plan de estudio
                self._generate_and_save_plan_in_tx(  # type: ignore[attr-defined]
                    cur, aspirante_id, hoy=date.today(), estado_plan="calibrado"
                )

                puntos = self._load_puntos_control(cur, aspirante_id)
                reportes = self._build_reportes_objetivos(cur, aspirante_id, puntos, hoy=date.today())
                reporte_obj = next((r for r in reportes if r.brecha_critica), reportes[0] if reportes else None)
            conn.commit()

        return CompletarDiagnosticoResponse(
            diagnostico_bloque_id=diagnostico_bloque_id,
            total=total,
            aciertos=aciertos,
            saltados=saltados,
            tiempo_total_seg=tiempo_total,
            resumen_temas=resumen_temas,
            reporte_objetivo=reporte_obj,
        )

    def crear_punto_control(
        self, aspirante_id: UUID, req: CrearPuntoControlRequest
    ) -> PuntoControlOut | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT o.id, c.nombre, i.nombre_corto
                    FROM public.objetivos_admision o
                    INNER JOIN public.carreras c ON c.id = o.carrera_id
                    INNER JOIN public.areas_divisiones a ON a.id = c.area_id
                    INNER JOIN public.instituciones i ON i.id = a.institucion_id
                    WHERE o.id = %s AND o.aspirante_id = %s
                    """,
                    (req.objetivo_id, aspirante_id),
                )
                obj_row = cur.fetchone()
                if obj_row is None:
                    return None

                puntos_prev = self._load_puntos_control(cur, aspirante_id)
                reportes = self._build_reportes_objetivos(cur, aspirante_id, puntos_prev, hoy=date.today())
                rep = next((r for r in reportes if r.objetivo_id == req.objetivo_id), None)
                evidencia = (
                    {
                        "dominio_promedio": rep.dominio_promedio,
                        "semanas_restantes": rep.semanas_restantes,
                        "resumen_honesto": rep.resumen_honesto,
                    }
                    if rep
                    else {}
                )

                cur.execute(
                    """
                    INSERT INTO public.puntos_control (
                        aspirante_id, objetivo_id, fecha_programada, estado, resumen_evidencia
                    )
                    VALUES (%s, %s, %s, 'pendiente', %s)
                    RETURNING id, fecha_programada, estado, decision, resumen_evidencia, resuelto_at
                    """,
                    (aspirante_id, req.objetivo_id, req.fecha_programada, Jsonb(evidencia)),
                )
                row = cur.fetchone()
            conn.commit()

        return PuntoControlOut(
            id=row[0],
            objetivo_id=req.objetivo_id,
            carrera_nombre=obj_row[1],
            institucion_nombre=obj_row[2],
            fecha_programada=row[1],
            estado=row[2],
            decision=row[3],
            resumen_evidencia=dict(row[4] or {}),
            resuelto_at=row[5],
        )

    def resolver_punto_control(
        self,
        aspirante_id: UUID,
        punto_control_id: UUID,
        req: ResolverPuntoControlRequest,
    ) -> ResolverPuntoControlResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.puntos_control
                    SET estado = 'resuelto',
                        decision = %s,
                        resuelto_at = now()
                    WHERE id = %s AND aspirante_id = %s
                    RETURNING id, objetivo_id, fecha_programada, estado, decision, resumen_evidencia, resuelto_at
                    """,
                    (req.decision, punto_control_id, aspirante_id),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                objetivo_id = row[1]

                if req.decision == "bajar_a_secundario":
                    cur.execute(
                        """
                        UPDATE public.objetivos_admision
                        SET prioridad = 'secundario', updated_at = now()
                        WHERE id = %s AND aspirante_id = %s
                        """,
                        (objetivo_id, aspirante_id),
                    )
                elif req.decision == "pausar_o_retirar":
                    cur.execute(
                        """
                        UPDATE public.objetivos_admision
                        SET estado = 'pausado', updated_at = now()
                        WHERE id = %s AND aspirante_id = %s
                        """,
                        (objetivo_id, aspirante_id),
                    )

                cur.execute(
                    """
                    SELECT c.nombre, i.nombre_corto
                    FROM public.objetivos_admision o
                    INNER JOIN public.carreras c ON c.id = o.carrera_id
                    INNER JOIN public.areas_divisiones a ON a.id = c.area_id
                    INNER JOIN public.instituciones i ON i.id = a.institucion_id
                    WHERE o.id = %s
                    """,
                    (objetivo_id,),
                )
                names = cur.fetchone()

                regenerated: PlanConCalendarioResponse | None = self._generate_and_save_plan_in_tx(  # type: ignore[attr-defined]
                    cur, aspirante_id, hoy=date.today()
                )
            conn.commit()

        pc = PuntoControlOut(
            id=row[0],
            objetivo_id=objetivo_id,
            carrera_nombre=names[0] if names else "",
            institucion_nombre=names[1] if names else "",
            fecha_programada=row[2],
            estado=row[3],
            decision=row[4],
            resumen_evidencia=dict(row[5] or {}),
            resuelto_at=row[6],
        )
        return ResolverPuntoControlResponse(
            punto_control=pc,
            plan=regenerated.plan if regenerated else None,
            calendario=regenerated.calendario if regenerated else None,
        )
