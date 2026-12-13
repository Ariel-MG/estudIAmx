from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from estudiamx_api.practica import actualizar_dominio_con_intento, es_atasco_tiempo
from estudiamx_api.schemas import (
    DesgloseMateriaSimulacroOut,
    FinalizarSimulacroRequest,
    FinalizarSimulacroResponse,
    FrescuraResumenOut,
    IniciarSimulacroRequest,
    IniciarSimulacroResponse,
    OpcionDiagnosticoOut,
    ProgresoSimulacroRequest,
    ProgresoSimulacroResponse,
    ReactivoSimulacroOut,
    SimulacroResumenOut,
)
from estudiamx_api.scoring import calcular_puntaje_ponderado

# Margen para respuestas que salieron del cliente justo al expirar (latencia de red).
GRACIA_ENVIO = timedelta(seconds=30)
# Un envío se considera corte por reloj si llega a lo más 5 s antes de `expira_at`.
TOLERANCIA_CORTE = timedelta(seconds=5)


class SimulacroCerrado(Exception):
    """El Simulacro ya no acepta respuestas: terminó o se le acabó el tiempo oficial."""


class PostgresSimulacrosOpsMixin:
    """Operaciones de Simulacros completos por Institución y revisión desacoplada (Ticket 12)."""

    _pool: ConnectionPool

    def iniciar_simulacro(
        self, aspirante_id: UUID, req: IniciarSimulacroRequest
    ) -> IniciarSimulacroResponse | None:
        self.cerrar_simulacros_vencidos(aspirante_id)
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                examen_id = req.examen_id
                objetivo_id = req.objetivo_id

                if examen_id is None and objetivo_id is not None:
                    cur.execute(
                        """
                        SELECT c.examen_id
                        FROM public.objetivos_admision o
                        INNER JOIN public.carreras c ON c.id = o.carrera_id
                        WHERE o.id = %s AND o.aspirante_id = %s
                        """,
                        (objetivo_id, aspirante_id),
                    )
                    row = cur.fetchone()
                    if row is None:
                        return None
                    examen_id = row[0]

                if examen_id is None:
                    cur.execute(
                        """
                        SELECT o.id, c.examen_id
                        FROM public.objetivos_admision o
                        INNER JOIN public.carreras c ON c.id = o.carrera_id
                        WHERE o.aspirante_id = %s AND o.estado = 'activo'
                        ORDER BY CASE o.prioridad WHEN 'principal' THEN 0 ELSE 1 END, o.created_at ASC
                        LIMIT 1
                        """,
                        (aspirante_id,),
                    )
                    row = cur.fetchone()
                    if row is None:
                        return None
                    objetivo_id, examen_id = row[0], row[1]

                cur.execute(
                    """
                    SELECT
                        e.id, e.nombre, i.nombre_corto, e.num_incisos,
                        e.duracion_minutos, e.total_reactivos
                    FROM public.examenes_admision e
                    INNER JOIN public.instituciones i ON i.id = e.institucion_id
                    WHERE e.id = %s
                    """,
                    (examen_id,),
                )
                ex_row = cur.fetchone()
                if ex_row is None:
                    return None
                _, examen_nombre, inst_nombre, num_incisos, duracion_min, _total_oficial = (
                    ex_row[0],
                    ex_row[1],
                    ex_row[2],
                    int(ex_row[3]),
                    int(ex_row[4]),
                    int(ex_row[5]),
                )

                # Historial de reactivos y grupos ya vistos para política de frescura
                cur.execute(
                    """
                    SELECT reactivo_id, MAX(created_at) AS ultima_vez
                    FROM (
                        SELECT reactivo_id, created_at FROM public.intentos WHERE aspirante_id = %s
                        UNION ALL
                        SELECT reactivo_id, created_at FROM public.diagnostico_intentos WHERE aspirante_id = %s
                    ) h
                    GROUP BY reactivo_id
                    """,
                    (aspirante_id, aspirante_id),
                )
                seen_reactivos: dict[UUID, datetime] = {r[0]: r[1] for r in cur.fetchall()}

                seen_grupos: set[UUID] = set()
                if seen_reactivos:
                    cur.execute(
                        """
                        SELECT DISTINCT grupo_variacion_id
                        FROM public.reactivos
                        WHERE id = ANY(%s::uuid[]) AND grupo_variacion_id IS NOT NULL
                        """,
                        (list(seen_reactivos.keys()),),
                    )
                    seen_grupos = {r[0] for r in cur.fetchall()}

                # Distribución oficial de materias por examen
                cur.execute(
                    """
                    SELECT sm.materia_id, SUM(sm.num_reactivos)::int
                    FROM public.secciones_teoricas st
                    INNER JOIN public.seccion_materias sm ON sm.seccion_id = st.id
                    WHERE st.examen_id = %s
                    GROUP BY sm.materia_id
                    ORDER BY SUM(sm.num_reactivos) DESC
                    """,
                    (examen_id,),
                )
                cuotas_materia = [(r[0], int(r[1])) for r in cur.fetchall() if int(r[1]) > 0]

                # Todos los reactivos publicados (no cuarentena) del examen de referencia
                cur.execute(
                    """
                    SELECT
                        r.id,
                        r.tema_id,
                        t.materia_id,
                        m.nombre AS materia_nombre,
                        r.grupo_variacion_id,
                        r.enunciado_md,
                        r.estimulo_tipo,
                        r.estimulo_contenido,
                        r.opciones
                    FROM public.reactivos r
                    INNER JOIN public.temas t ON t.id = r.tema_id
                    INNER JOIN public.materias m ON m.id = t.materia_id
                    WHERE r.examen_referencia_id = %s
                      AND r.estado = 'publicado'
                    ORDER BY r.slug ASC
                    """,
                    (examen_id,),
                )
                # Solo reactivos con el número oficial de incisos del examen.
                candidatos = [c for c in cur.fetchall() if len(c[8] or []) == num_incisos]
                if not candidatos:
                    return None

                def freshness_rank(row: tuple) -> tuple[int, float, str]:
                    rid: UUID = row[0]
                    gid: UUID | None = row[4]
                    if rid not in seen_reactivos and (gid is None or gid not in seen_grupos):
                        return (0, 0.0, str(rid))  # 1) nunca vistos
                    if rid not in seen_reactivos:
                        return (1, 0.0, str(rid))  # 2) variación equivalente
                    return (2, seen_reactivos[rid].timestamp(), str(rid))  # 3) reutilización antigua

                by_materia: dict[UUID, list[tuple]] = {}
                for c in candidatos:
                    by_materia.setdefault(c[2], []).append(c)
                for mlist in by_materia.values():
                    mlist.sort(key=freshness_rank)

                selected: list[tuple] = []
                advertencias: list[str] = []
                nombres_materia = {c[2]: c[3] for c in candidatos}

                # Cubrir la cuota oficial de cada Materia solo con reactivos de esa Materia
                # (nunca vistos -> variaciones -> reutilización antigua). Si el banco no
                # alcanza, el faltante NO se rellena con otras Materias: se avisa.
                for mat_id, cuota in cuotas_materia:
                    disponibles = by_materia.get(mat_id, [])[:cuota]
                    selected.extend(disponibles)
                    faltan = cuota - len(disponibles)
                    if faltan > 0:
                        advertencias.append(
                            f"Faltan {faltan} reactivos de "
                            f"{nombres_materia.get(mat_id, 'una Materia')} para la "
                            "distribución oficial; el Simulacro va incompleto en esa Materia."
                        )
                if not selected:
                    return None

                nunca_vistos = 0
                variaciones = 0
                reutilizados = 0
                for c in selected:
                    tier = freshness_rank(c)[0]
                    if tier == 0:
                        nunca_vistos += 1
                    elif tier == 1:
                        variaciones += 1
                    else:
                        reutilizados += 1

                frescura = FrescuraResumenOut(
                    nunca_vistos=nunca_vistos,
                    variaciones=variaciones,
                    reutilizados=reutilizados,
                )
                now_utc = datetime.now(tz=UTC)
                expira_at = now_utc + timedelta(minutes=duracion_min)
                reactivo_ids = [str(c[0]) for c in selected]

                cur.execute(
                    """
                    INSERT INTO public.simulacros (
                        aspirante_id,
                        objetivo_id,
                        examen_id,
                        estado,
                        duracion_oficial_min,
                        total_reactivos,
                        reactivo_ids,
                        frescura_resumen,
                        iniciado_at,
                        expira_at
                    )
                    VALUES (%s, %s, %s, 'en_curso', %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        aspirante_id,
                        objetivo_id,
                        examen_id,
                        duracion_min,
                        len(selected),
                        Jsonb(reactivo_ids),
                        Jsonb(frescura.model_dump()),
                        now_utc,
                        expira_at,
                    ),
                )
                simulacro_id = cur.fetchone()[0]

                reactivos_out = [
                    ReactivoSimulacroOut(
                        id=c[0],
                        orden=idx + 1,
                        tema_id=c[1],
                        materia_id=c[2],
                        materia_nombre=c[3],
                        enunciado_md=c[5],
                        estimulo_tipo=c[6],
                        estimulo_contenido=c[7],
                        opciones=[
                            OpcionDiagnosticoOut(clave=opt["clave"], texto_md=opt["texto_md"])
                            for opt in (c[8] or [])
                        ],
                    )
                    for idx, c in enumerate(selected)
                ]
            conn.commit()

        return IniciarSimulacroResponse(
            simulacro_id=simulacro_id,
            examen_id=examen_id,
            examen_nombre=examen_nombre,
            institucion_nombre=inst_nombre,
            num_incisos=num_incisos,
            duracion_oficial_min=duracion_min,
            total_reactivos=len(reactivos_out),
            iniciado_at=now_utc,
            expira_at=expira_at,
            reactivos=reactivos_out,
            frescura_resumen=frescura,
            advertencias=advertencias,
        )

    def reactivos_en_simulacro_en_curso(self, aspirante_id: UUID) -> set[str] | None:
        """Reactivos de los Simulacros que siguen corriendo (dentro de su tiempo oficial).
        `None` si el Aspirante no tiene ninguno en curso."""
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT reactivo_ids FROM public.simulacros
                WHERE aspirante_id = %s AND estado = 'en_curso' AND expira_at + %s >= now()
                """,
                (aspirante_id, GRACIA_ENVIO),
            )
            filas = cur.fetchall()
        if not filas:
            return None
        return {str(rid) for (ids,) in filas for rid in (ids or [])}

    def cerrar_simulacros_vencidos(self, aspirante_id: UUID) -> None:
        """Cierre perezoso: un Simulacro abandonado tras su tiempo oficial se corta por reloj
        con lo que alcanzó a guardar, para que sus errores lleguen al Cuaderno."""
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                self._cerrar_vencidos_in_tx(cur, aspirante_id)
            conn.commit()

    def _cerrar_vencidos_in_tx(self, cur: psycopg.Cursor, aspirante_id: UUID) -> None:
        cur.execute("SELECT to_regclass('public.simulacros')")
        row = cur.fetchone()
        if not row or row[0] is None:
            return
        cur.execute(
            """
            SELECT id FROM public.simulacros
            WHERE aspirante_id = %s AND estado = 'en_curso' AND expira_at + %s < now()
            """,
            (aspirante_id, GRACIA_ENVIO),
        )
        for (simulacro_id,) in cur.fetchall():
            self._finalizar_in_tx(cur, aspirante_id, simulacro_id, FinalizarSimulacroRequest())

    def guardar_progreso_simulacro(
        self,
        aspirante_id: UUID,
        simulacro_id: UUID,
        req: ProgresoSimulacroRequest,
    ) -> ProgresoSimulacroResponse | None:
        vencido = False
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT respuestas_guardadas, banderas_revision, pausas_emergencia,
                           estado, expira_at, reactivo_ids
                    FROM public.simulacros
                    WHERE id = %s AND aspirante_id = %s
                    FOR UPDATE
                    """,
                    (simulacro_id, aspirante_id),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                if row[3] != "en_curso":
                    raise SimulacroCerrado("Este Simulacro ya terminó; no admite más respuestas.")
                if datetime.now(tz=UTC) > row[4] + GRACIA_ENVIO:
                    # Se acabó el tiempo oficial: se corta por reloj con lo ya guardado.
                    self._finalizar_in_tx(cur, aspirante_id, simulacro_id, FinalizarSimulacroRequest())
                    vencido = True
                else:
                    validos = {str(rid) for rid in (row[5] or [])}
                    respuestas: dict[str, str] = dict(row[0] or {})
                    banderas: list[str] = list(row[1] or [])
                    pausas: list[dict[str, Any]] = list(row[2] or [])

                    if req.respuestas is not None:
                        respuestas.update(
                            {k: v for k, v in req.respuestas.items() if k in validos}
                        )
                    if req.banderas_revision is not None:
                        banderas = [b for b in req.banderas_revision if b in validos]
                    if req.pausa_emergencia is not None:
                        pausas.append(
                            {
                                "motivo": req.pausa_emergencia.motivo or "Pausa de emergencia",
                                "timestamp": req.pausa_emergencia.timestamp
                                or datetime.now(tz=UTC).isoformat(),
                            }
                        )

                    cur.execute(
                        """
                        UPDATE public.simulacros
                        SET respuestas_guardadas = %s,
                            banderas_revision = %s,
                            pausas_emergencia = %s
                        WHERE id = %s AND aspirante_id = %s
                        """,
                        (Jsonb(respuestas), Jsonb(banderas), Jsonb(pausas), simulacro_id, aspirante_id),
                    )
            conn.commit()

        if vencido:
            raise SimulacroCerrado(
                "Se acabó el tiempo oficial del Simulacro: se cerró con lo que guardaste."
            )
        return ProgresoSimulacroResponse(
            simulacro_id=simulacro_id,
            respuestas_guardadas=respuestas,
            banderas_revision=banderas,
            pausas_emergencia=pausas,
        )

    def finalizar_simulacro(
        self,
        aspirante_id: UUID,
        simulacro_id: UUID,
        req: FinalizarSimulacroRequest,
    ) -> FinalizarSimulacroResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                res = self._finalizar_in_tx(cur, aspirante_id, simulacro_id, req)
            conn.commit()
        return res

    def _finalizar_in_tx(
        self,
        cur: psycopg.Cursor,
        aspirante_id: UUID,
        simulacro_id: UUID,
        req: FinalizarSimulacroRequest,
    ) -> FinalizarSimulacroResponse | None:
        """Califica y cierra el Simulacro. Idempotente: si ya estaba cerrado devuelve el
        resultado guardado sin volver a registrar intentos, Dominio ni Cuaderno.

        El servidor decide el corte por reloj (no el cliente): respuestas que llegan después de
        `expira_at` + gracia se ignoran y los blancos de un corte por reloj se etiquetan
        *Falta de tiempo*.
        """
        cur.execute(
            """
            SELECT
                s.examen_id,
                s.reactivo_ids,
                s.respuestas_guardadas,
                s.pausas_emergencia,
                e.reglas_ponderacion,
                e.institucion_id,
                s.estado,
                s.expira_at
            FROM public.simulacros s
            INNER JOIN public.examenes_admision e ON e.id = s.examen_id
            WHERE s.id = %s AND s.aspirante_id = %s
            FOR UPDATE OF s
            """,
            (simulacro_id, aspirante_id),
        )
        srow = cur.fetchone()
        if srow is None:
            return None
        if srow[6] != "en_curso":
            return self._resultado_guardado(cur, aspirante_id, simulacro_id)

        ahora = datetime.now(tz=UTC)
        expira_at: datetime = srow[7]
        por_reloj = ahora >= expira_at - TOLERANCIA_CORTE
        a_tiempo = ahora <= expira_at + GRACIA_ENVIO

        reactivo_ids = [UUID(rid) for rid in (srow[1] or [])]
        validos = {str(rid) for rid in reactivo_ids}
        respuestas: dict[str, str] = dict(srow[2] or {})
        if a_tiempo:
            respuestas.update({k: v for k, v in req.respuestas.items() if k in validos})
        reglas_ponderacion: dict[str, Any] = dict(srow[4] or {})
        institucion_id: UUID = srow[5]
        tiempos = (req.tiempos_por_reactivo or {}) if a_tiempo else {}

        cur.execute(
            """
            SELECT
                r.id, r.tema_id, t.materia_id, m.nombre,
                r.respuesta_correcta, r.tiempo_objetivo_seg
            FROM public.reactivos r
            INNER JOIN public.temas t ON t.id = r.tema_id
            INNER JOIN public.materias m ON m.id = t.materia_id
            WHERE r.id = ANY(%s::uuid[])
            """,
            (reactivo_ids,),
        )
        info_by_id = {r[0]: r for r in cur.fetchall()}

        total = len(reactivo_ids)
        aciertos = 0
        errores_enviados = 0
        mat_stats: dict[UUID, list[Any]] = {}  # mat_id -> [nombre, aciertos, total]

        for rid in reactivo_ids:
            info = info_by_id.get(rid)
            if info is None:
                continue
            tema_id, mat_id, mat_nombre, correcta, tiempo_obj = (
                info[1],
                info[2],
                info[3],
                str(info[4]).strip().upper(),
                int(info[5]),
            )
            elegida_raw = respuestas.get(str(rid))
            elegida = elegida_raw.strip().upper() if elegida_raw else None
            tiempo_seg = max(0, int(tiempos.get(str(rid), 0)))
            es_blanco = elegida is None or elegida == ""
            es_correcto = (not es_blanco) and (elegida == correcta)
            atasco = es_atasco_tiempo(
                es_correcto=es_correcto,
                tiempo_activo_seg=tiempo_seg,
                tiempo_objetivo_seg=tiempo_obj,
            )

            if es_correcto:
                aciertos += 1

            ms = mat_stats.setdefault(mat_id, [mat_nombre, 0, 0])
            ms[1] += 1 if es_correcto else 0
            ms[2] += 1

            cur.execute(
                """
                INSERT INTO public.intentos (
                    client_intento_id,
                    aspirante_id,
                    reactivo_id,
                    tema_id,
                    origen_sesion,
                    opcion_elegida,
                    es_correcto,
                    tiempo_activo_seg,
                    atasco_tiempo
                )
                VALUES (%s, %s, %s, %s, 'simulacro', %s, %s, %s, %s)
                RETURNING id
                """,
                (uuid4(), aspirante_id, rid, tema_id, elegida, es_correcto, tiempo_seg, atasco),
            )
            intento_id = cur.fetchone()[0]

            cur.execute(
                """
                SELECT nivel_dominio, intentos_totales, aciertos_totales
                FROM public.dominio_temas
                WHERE aspirante_id = %s AND tema_id = %s
                """,
                (aspirante_id, tema_id),
            )
            prev = cur.fetchone()
            dom_prev = float(prev[0]) if prev else 0.0
            int_prev = int(prev[1]) if prev else 0
            aci_prev = int(prev[2]) if prev else 0
            dom_nuevo = actualizar_dominio_con_intento(
                dominio_actual=dom_prev,
                intentos_previos=int_prev,
                es_correcto=es_correcto,
                atasco_tiempo=atasco,
            )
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
                (
                    aspirante_id,
                    tema_id,
                    dom_nuevo,
                    int_prev + 1,
                    aci_prev + (1 if es_correcto else 0),
                ),
            )

            # Fallos, blancos y atascos van al Cuaderno de errores. *Falta de tiempo* solo se
            # asigna sola a un atasco o a un blanco por reloj; el resto lo clasifica el Aspirante.
            if not es_correcto or atasco:
                auto_razon = (
                    "falta_tiempo_atasco" if (atasco or (es_blanco and por_reloj)) else None
                )
                cur.execute(
                    """
                    INSERT INTO public.entradas_error (
                        aspirante_id, reactivo_id, tema_id, materia_id, institucion_id,
                        ultimo_intento_id, origen, estado, razon, veces_fallado,
                        ultimo_fallo_at, elegible_repaso_at, superada_at
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, 'simulacro', 'pendiente', %s,
                        1, now(), now() + interval '24 hours', NULL
                    )
                    ON CONFLICT (aspirante_id, reactivo_id) DO UPDATE SET
                        ultimo_intento_id = EXCLUDED.ultimo_intento_id,
                        origen = 'simulacro',
                        estado = 'pendiente',
                        razon = COALESCE(EXCLUDED.razon, public.entradas_error.razon),
                        veces_fallado = public.entradas_error.veces_fallado + 1,
                        ultimo_fallo_at = now(),
                        elegible_repaso_at = now() + interval '24 hours',
                        superada_at = NULL,
                        updated_at = now()
                    """,
                    (
                        aspirante_id,
                        rid,
                        tema_id,
                        mat_id,
                        institucion_id,
                        intento_id,
                        auto_razon,
                    ),
                )
                errores_enviados += 1

        # Ponderación oficial (70/30 UAM solo si hay promedio_bachillerato en la Entrevista)
        cur.execute(
            "SELECT promedio_bachillerato FROM public.entrevista_inicial WHERE aspirante_id = %s",
            (aspirante_id,),
        )
        prow = cur.fetchone()
        promedio_bach = float(prow[0]) if prow and prow[0] is not None else None

        resultado_pond = calcular_puntaje_ponderado(
            aciertos=aciertos,
            total_reactivos=max(1, total),
            reglas_ponderacion=reglas_ponderacion,
            promedio_bachillerato=promedio_bach,
        )
        porcentaje = round((aciertos / max(1, total)) * 100.0, 2)
        detalle_pond = {
            **reglas_ponderacion,
            "promedio_bachillerato": promedio_bach,
            "puntaje_examen": resultado_pond.puntaje_examen,
            "cumple_promedio_minimo": resultado_pond.cumple_promedio_minimo,
            "ponderacion_aplicada": resultado_pond.ponderacion_aplicada,
        }
        desglose = [
            DesgloseMateriaSimulacroOut(
                materia_id=mid,
                materia_nombre=vals[0],
                aciertos=vals[1],
                total=vals[2],
                porcentaje=round((vals[1] / max(1, vals[2])) * 100.0, 2),
            )
            for mid, vals in sorted(mat_stats.items(), key=lambda x: x[1][0])
        ]
        estado_final = "corte_automatico" if por_reloj else "finalizado"

        cur.execute(
            """
            UPDATE public.simulacros
            SET estado = %s,
                respuestas_guardadas = %s,
                aciertos = %s,
                porcentaje_aciertos = %s,
                puntaje_ponderado = %s,
                detalle_ponderacion = %s,
                desglose_materias = %s,
                errores_enviados_cuaderno = %s,
                finalizado_at = now()
            WHERE id = %s AND aspirante_id = %s
            """,
            (
                estado_final,
                Jsonb(respuestas),
                aciertos,
                porcentaje,
                resultado_pond.puntaje_final,
                Jsonb(detalle_pond),
                Jsonb([d.model_dump(mode="json") for d in desglose]),
                errores_enviados,
                simulacro_id,
                aspirante_id,
            ),
        )
        return self._resultado_guardado(cur, aspirante_id, simulacro_id)

    def _resultado_guardado(
        self, cur: psycopg.Cursor, aspirante_id: UUID, simulacro_id: UUID
    ) -> FinalizarSimulacroResponse | None:
        cur.execute(
            """
            SELECT estado, aciertos, total_reactivos, porcentaje_aciertos, puntaje_ponderado,
                   detalle_ponderacion, pausas_emergencia, desglose_materias,
                   errores_enviados_cuaderno
            FROM public.simulacros
            WHERE id = %s AND aspirante_id = %s
            """,
            (simulacro_id, aspirante_id),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return FinalizarSimulacroResponse(
            simulacro_id=simulacro_id,
            estado=row[0],
            aciertos=int(row[1] or 0),
            total_reactivos=int(row[2]),
            porcentaje_aciertos=float(row[3] or 0),
            puntaje_ponderado=float(row[4]) if row[4] is not None else None,
            detalle_ponderacion=dict(row[5] or {}),
            pausas_emergencia=list(row[6] or []),
            desglose_materias=[DesgloseMateriaSimulacroOut(**d) for d in (row[7] or [])],
            errores_enviados_cuaderno=int(row[8] or 0),
        )

    def listar_simulacros(self, aspirante_id: UUID) -> list[SimulacroResumenOut]:
        self.cerrar_simulacros_vencidos(aspirante_id)
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    s.id, s.examen_id, e.nombre, i.nombre_corto, s.estado,
                    s.total_reactivos, s.aciertos, s.porcentaje_aciertos,
                    s.puntaje_ponderado, s.iniciado_at, s.finalizado_at
                FROM public.simulacros s
                INNER JOIN public.examenes_admision e ON e.id = s.examen_id
                INNER JOIN public.instituciones i ON i.id = e.institucion_id
                WHERE s.aspirante_id = %s
                ORDER BY s.iniciado_at DESC
                LIMIT 20
                """,
                (aspirante_id,),
            )
            return [
                SimulacroResumenOut(
                    simulacro_id=r[0],
                    examen_id=r[1],
                    examen_nombre=r[2],
                    institucion_nombre=r[3],
                    estado=r[4],
                    total_reactivos=int(r[5]),
                    aciertos=int(r[6]) if r[6] is not None else None,
                    porcentaje_aciertos=float(r[7]) if r[7] is not None else None,
                    puntaje_ponderado=float(r[8]) if r[8] is not None else None,
                    iniciado_at=r[9],
                    finalizado_at=r[10],
                )
                for r in cur.fetchall()
            ]
