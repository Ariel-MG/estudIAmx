from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import psycopg
from psycopg_pool import ConnectionPool

from estudiamx_api.practica import (
    actualizar_dominio_con_intento,
    es_atasco_tiempo,
    estilo_etiqueta_examen,
    normalizar_opcion_elegida,
    razon_automatica_error,
)
from estudiamx_api.schemas import (
    ActualizarEntradaErrorRequest,
    CuadernoErroresResponse,
    EntradaErrorOut,
    IniciarRepasoErroresResponse,
    OpcionDiagnosticoOut,
    ReactivoPracticaOut,
    RepasoErrorItemOut,
    ResponderRepasoErrorRequest,
    ResponderRepasoErrorResponse,
)


def _resumen_enunciado(enunciado: str, max_len: int = 120) -> str:
    limpio = " ".join(enunciado.split())
    if len(limpio) <= max_len:
        return limpio
    return f"{limpio[: max_len - 1].rstrip()}…"


def _row_to_entrada_error(row: tuple, now_utc: datetime) -> EntradaErrorOut:
    elegible_at: datetime = row[13]
    estado: str = row[9]
    es_elegible = estado == "pendiente" and elegible_at <= now_utc
    return EntradaErrorOut(
        id=row[0],
        reactivo_id=row[1],
        reactivo_enunciado_resumen=_resumen_enunciado(str(row[2])),
        tema_id=row[3],
        tema_nombre=row[4],
        materia_id=row[5],
        materia_nombre=row[6],
        institucion_id=row[7],
        institucion_nombre=row[8],
        estado=estado,  # type: ignore[arg-type]
        razon=row[10],
        nota_breve=row[11],
        veces_fallado=int(row[12]),
        ultimo_fallo_at=row[14],
        elegible_repaso_at=elegible_at,
        es_elegible_ahora=es_elegible,
    )


class PostgresErroresOpsMixin:
    """Operaciones del Cuaderno de errores y repaso diferido >=24h (Ticket 10)."""

    _pool: ConnectionPool

    def list_entradas_error(
        self,
        aspirante_id: UUID,
        *,
        materia_id: UUID | None = None,
        tema_id: UUID | None = None,
        institucion_id: UUID | None = None,
        razon: str | None = None,
        estado: str | None = None,
    ) -> CuadernoErroresResponse:
        # Un Simulacro abandonado tras su tiempo oficial se corta aquí para que sus
        # errores aparezcan en el Cuaderno aunque el Aspirante nunca lo haya enviado.
        self.cerrar_simulacros_vencidos(aspirante_id)  # type: ignore[attr-defined]
        now_utc = datetime.now(tz=UTC)
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) FILTER (WHERE estado = 'pendiente') AS total_pendientes,
                    COUNT(*) FILTER (
                        WHERE estado = 'pendiente' AND elegible_repaso_at <= now()
                    ) AS total_elegibles,
                    COUNT(*) FILTER (WHERE estado = 'superada') AS total_superadas
                FROM public.entradas_error
                WHERE aspirante_id = %s
                """,
                (aspirante_id,),
            )
            counts = cur.fetchone()
            total_pend = int(counts[0]) if counts else 0
            total_eleg = int(counts[1]) if counts else 0
            total_sup = int(counts[2]) if counts else 0

            clauses = ["ee.aspirante_id = %s"]
            params: list[object] = [aspirante_id]
            if materia_id is not None:
                clauses.append("ee.materia_id = %s")
                params.append(materia_id)
            if tema_id is not None:
                clauses.append("ee.tema_id = %s")
                params.append(tema_id)
            if institucion_id is not None:
                clauses.append("ee.institucion_id = %s")
                params.append(institucion_id)
            if razon is not None:
                clauses.append("ee.razon = %s")
                params.append(razon)
            if estado is not None:
                clauses.append("ee.estado = %s")
                params.append(estado)

            where_sql = " AND ".join(clauses)
            cur.execute(
                f"""
                SELECT
                    ee.id,
                    ee.reactivo_id,
                    r.enunciado_md,
                    ee.tema_id,
                    t.nombre AS tema_nombre,
                    ee.materia_id,
                    m.nombre AS materia_nombre,
                    ee.institucion_id,
                    i.nombre_corto AS institucion_nombre,
                    ee.estado,
                    ee.razon,
                    ee.nota_breve,
                    ee.veces_fallado,
                    ee.elegible_repaso_at,
                    ee.ultimo_fallo_at
                FROM public.entradas_error ee
                INNER JOIN public.reactivos r ON r.id = ee.reactivo_id
                INNER JOIN public.temas t ON t.id = ee.tema_id
                INNER JOIN public.materias m ON m.id = ee.materia_id
                LEFT JOIN public.instituciones i ON i.id = ee.institucion_id
                WHERE {where_sql}
                ORDER BY
                    CASE ee.estado WHEN 'pendiente' THEN 0 ELSE 1 END,
                    ee.elegible_repaso_at ASC,
                    ee.ultimo_fallo_at DESC
                """,
                params,
            )
            entradas = [_row_to_entrada_error(row, now_utc) for row in cur.fetchall()]

        return CuadernoErroresResponse(
            total_pendientes=total_pend,
            total_elegibles_repaso=total_eleg,
            total_superadas=total_sup,
            entradas=entradas,
        )

    def actualizar_entrada_error(
        self,
        aspirante_id: UUID,
        entrada_id: UUID,
        req: ActualizarEntradaErrorRequest,
    ) -> EntradaErrorOut | None:
        now_utc = datetime.now(tz=UTC)
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT razon, nota_breve FROM public.entradas_error WHERE id = %s AND aspirante_id = %s",
                    (entrada_id, aspirante_id),
                )
                prev = cur.fetchone()
                if prev is None:
                    return None

                new_razon = req.razon if "razon" in req.model_fields_set else prev[0]
                new_nota = req.nota_breve if "nota_breve" in req.model_fields_set else prev[1]

                cur.execute(
                    """
                    UPDATE public.entradas_error
                    SET razon = %s,
                        nota_breve = %s,
                        updated_at = now()
                    WHERE id = %s AND aspirante_id = %s
                    """,
                    (new_razon, new_nota, entrada_id, aspirante_id),
                )
                cur.execute(
                    """
                    SELECT
                        ee.id,
                        ee.reactivo_id,
                        r.enunciado_md,
                        ee.tema_id,
                        t.nombre AS tema_nombre,
                        ee.materia_id,
                        m.nombre AS materia_nombre,
                        ee.institucion_id,
                        i.nombre_corto AS institucion_nombre,
                        ee.estado,
                        ee.razon,
                        ee.nota_breve,
                        ee.veces_fallado,
                        ee.elegible_repaso_at,
                        ee.ultimo_fallo_at
                    FROM public.entradas_error ee
                    INNER JOIN public.reactivos r ON r.id = ee.reactivo_id
                    INNER JOIN public.temas t ON t.id = ee.tema_id
                    INNER JOIN public.materias m ON m.id = ee.materia_id
                    LEFT JOIN public.instituciones i ON i.id = ee.institucion_id
                    WHERE ee.id = %s
                    """,
                    (entrada_id,),
                )
                row = cur.fetchone()
            conn.commit()
        return _row_to_entrada_error(row, now_utc) if row else None

    def _fetch_reactivo_practica_out(
        self, cur: psycopg.Cursor, reactivo_id: UUID
    ) -> ReactivoPracticaOut | None:
        cur.execute(
            """
            SELECT
                r.id,
                r.tema_id,
                e.nombre AS examen_nombre,
                i.nombre_corto AS inst_corto,
                e.num_incisos,
                r.tiempo_objetivo_seg,
                r.enunciado_md,
                r.estimulo_tipo,
                r.estimulo_contenido,
                r.opciones
            FROM public.reactivos r
            INNER JOIN public.examenes_admision e ON e.id = r.examen_referencia_id
            INNER JOIN public.instituciones i ON i.id = e.institucion_id
            WHERE r.id = %s AND r.estado = 'publicado'
            """,
            (reactivo_id,),
        )
        r = cur.fetchone()
        if r is None:
            return None
        return ReactivoPracticaOut(
            id=r[0],
            tema_id=r[1],
            examen_referencia_nombre=r[2],
            estilo_etiqueta=estilo_etiqueta_examen(r[3]),
            num_incisos=int(r[4]),
            tiempo_objetivo_seg=int(r[5]),
            enunciado_md=r[6],
            estimulo_tipo=r[7],
            estimulo_contenido=r[8],
            opciones=[
                OpcionDiagnosticoOut(clave=opt["clave"], texto_md=opt["texto_md"])
                for opt in (r[9] or [])
            ],
        )

    def iniciar_repaso_errores(
        self, aspirante_id: UUID, *, limite: int = 10
    ) -> IniciarRepasoErroresResponse:
        items: list[RepasoErrorItemOut] = []
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT ee.id, ee.reactivo_id, r.grupo_variacion_id
                FROM public.entradas_error ee
                INNER JOIN public.reactivos r ON r.id = ee.reactivo_id
                WHERE ee.aspirante_id = %s
                  AND ee.estado = 'pendiente'
                  AND ee.elegible_repaso_at <= now()
                ORDER BY ee.veces_fallado DESC, ee.elegible_repaso_at ASC
                LIMIT %s
                """,
                (aspirante_id, limite),
            )
            eligible_rows = cur.fetchall()

            for entrada_id, orig_reactivo_id, grupo_id in eligible_rows:
                chosen_id = orig_reactivo_id
                es_variacion = False

                if grupo_id is not None:
                    cur.execute(
                        """
                        SELECT id
                        FROM public.reactivos
                        WHERE grupo_variacion_id = %s
                          AND id <> %s
                          AND estado = 'publicado'
                        ORDER BY es_variacion DESC, slug ASC
                        LIMIT 1
                        """,
                        (grupo_id, orig_reactivo_id),
                    )
                    vrow = cur.fetchone()
                    if vrow is not None:
                        chosen_id = vrow[0]
                        es_variacion = True

                reactivo_out = self._fetch_reactivo_practica_out(cur, chosen_id)
                if reactivo_out is None and chosen_id != orig_reactivo_id:
                    reactivo_out = self._fetch_reactivo_practica_out(cur, orig_reactivo_id)
                    es_variacion = False
                if reactivo_out is None:
                    continue

                items.append(
                    RepasoErrorItemOut(
                        entrada_error_id=entrada_id,
                        reactivo_original_id=orig_reactivo_id,
                        es_variacion_equivalente=es_variacion,
                        reactivo=reactivo_out,
                    )
                )

        return IniciarRepasoErroresResponse(total=len(items), items=items)

    def responder_repaso_error(
        self, aspirante_id: UUID, req: ResponderRepasoErrorRequest
    ) -> ResponderRepasoErrorResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, estado, elegible_repaso_at <= now() AS es_elegible
                    FROM public.entradas_error
                    WHERE id = %s AND aspirante_id = %s
                    """,
                    (req.entrada_error_id, aspirante_id),
                )
                erow = cur.fetchone()
                if erow is None:
                    return None
                es_elegible = bool(erow[2])

                cur.execute(
                    """
                    SELECT tema_id, respuesta_correcta, opciones, desarrollo_paso_a_paso_md, tiempo_objetivo_seg
                    FROM public.reactivos
                    WHERE id = %s
                    """,
                    (req.reactivo_id,),
                )
                rrow = cur.fetchone()
                if rrow is None:
                    return None
                tema_id, correcta, opciones, desarrollo_md, tiempo_obj = (
                    rrow[0],
                    str(rrow[1]).strip().upper(),
                    rrow[2] or [],
                    rrow[3],
                    int(rrow[4]),
                )
                explicaciones = {
                    str(opt["clave"]).strip().upper(): str(opt.get("explicacion_md", ""))
                    for opt in opciones
                }
                elegida = normalizar_opcion_elegida(req.opcion_elegida)
                es_correcto = elegida is not None and elegida == correcta
                atasco = es_atasco_tiempo(
                    es_correcto=es_correcto,
                    tiempo_activo_seg=req.tiempo_activo_seg,
                    tiempo_objetivo_seg=tiempo_obj,
                )

                # Registrar intento con origen_sesion = 'repaso_errores' (idempotente)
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
                    VALUES (%s, %s, %s, %s, 'repaso_errores', %s, %s, %s, %s)
                    ON CONFLICT (aspirante_id, client_intento_id) DO NOTHING
                    RETURNING id
                    """,
                    (
                        req.client_intento_id,
                        aspirante_id,
                        req.reactivo_id,
                        tema_id,
                        elegida,
                        es_correcto,
                        req.tiempo_activo_seg,
                        atasco,
                    ),
                )
                inserted = cur.fetchone()
                intento_id = inserted[0] if inserted else None

                # Actualizar dominio_temas si el intento es nuevo
                if intento_id is not None:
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
                    intentos_prev = int(prev[1]) if prev else 0
                    aciertos_prev = int(prev[2]) if prev else 0
                    dominio_nuevo = actualizar_dominio_con_intento(
                        dominio_actual=dom_prev,
                        intentos_previos=intentos_prev,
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
                            dominio_nuevo,
                            intentos_prev + 1,
                            aciertos_prev + (1 if es_correcto else 0),
                        ),
                    )

                # Superación estricta: acierto ágil (sin atasco) Y diferido (>=24h)
                superada = es_correcto and not atasco and es_elegible
                if superada:
                    estado_nuevo = "superada"
                    cur.execute(
                        """
                        UPDATE public.entradas_error
                        SET estado = 'superada',
                            superada_at = now(),
                            ultimo_intento_id = COALESCE(%s, ultimo_intento_id),
                            updated_at = now()
                        WHERE id = %s AND aspirante_id = %s
                        """,
                        (intento_id, req.entrada_error_id, aspirante_id),
                    )
                else:
                    estado_nuevo = "pendiente"
                    if not es_correcto or atasco:
                        auto_razon = razon_automatica_error(
                            opcion_elegida=elegida, atasco_tiempo=atasco
                        )
                        cur.execute(
                            """
                            UPDATE public.entradas_error
                            SET estado = 'pendiente',
                                veces_fallado = veces_fallado + 1,
                                razon = COALESCE(%s, razon),
                                ultimo_fallo_at = now(),
                                elegible_repaso_at = now() + interval '24 hours',
                                ultimo_intento_id = COALESCE(%s, ultimo_intento_id),
                                updated_at = now()
                            WHERE id = %s AND aspirante_id = %s
                            """,
                            (auto_razon, intento_id, req.entrada_error_id, aspirante_id),
                        )
            conn.commit()

        return ResponderRepasoErrorResponse(
            entrada_error_id=req.entrada_error_id,
            estado_nuevo=estado_nuevo,  # type: ignore[arg-type]
            superada=superada,
            es_correcto=es_correcto,
            atasco_tiempo=atasco,
            respuesta_correcta=correcta,
            explicacion_elegida_md=explicaciones.get(elegida, "") if elegida is not None else "",
            explicacion_correcta_md=explicaciones.get(correcta, ""),
            desarrollo_paso_a_paso_md=desarrollo_md,
        )
