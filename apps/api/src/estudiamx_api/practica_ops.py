from __future__ import annotations

from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from estudiamx_api.practica import (
    actualizar_dominio_con_intento,
    es_atasco_tiempo,
    estilo_etiqueta_examen,
    normalizar_opcion_elegida,
    razon_automatica_error,
    seleccionar_reactivos_sin_repeticion,
)
from estudiamx_api.schemas import (
    CerrarPracticaRequest,
    CerrarPracticaResponse,
    FichaConceptoOut,
    IniciarPracticaRequest,
    IniciarPracticaResponse,
    IntentoPracticaRequest,
    IntentoPracticaResponse,
    OpcionDiagnosticoOut,
    ReactivoPracticaOut,
    ReportarReactivoRequest,
    ReportarReactivoResponse,
    SincronizarIntentosRequest,
    SincronizarIntentosResponse,
)


class PostgresPracticaOpsMixin:
    """Operaciones de Práctica en modo foco, Ficha de concepto y cuarentena (Ticket 09)."""

    _pool: ConnectionPool

    def get_ficha_tema(self, tema_id: UUID) -> FichaConceptoOut | None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    f.id,
                    f.tema_id,
                    t.nombre AS tema_nombre,
                    f.titulo,
                    f.idea_central,
                    f.desarrollo_md,
                    f.formula_latex,
                    f.ejemplo_resuelto_md,
                    f.error_tipico,
                    f.palabras_aprox
                FROM public.fichas_concepto f
                INNER JOIN public.temas t ON t.id = f.tema_id
                WHERE f.tema_id = %s AND f.estado = 'publicada'
                """,
                (tema_id,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return FichaConceptoOut(
            id=row[0],
            tema_id=row[1],
            tema_nombre=row[2],
            titulo=row[3],
            idea_central=row[4],
            desarrollo_md=row[5],
            formula_latex=row[6],
            ejemplo_resuelto_md=row[7],
            error_tipico=row[8],
            palabras_aprox=int(row[9]),
        )

    def iniciar_practica(
        self, aspirante_id: UUID, req: IniciarPracticaRequest
    ) -> IniciarPracticaResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT nombre FROM public.temas WHERE id = %s", (req.tema_id,))
                trow = cur.fetchone()
                if trow is None:
                    return None
                tema_nombre = trow[0]

                cur.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM public.fichas_concepto
                        WHERE tema_id = %s AND estado = 'publicada'
                    )
                    """,
                    (req.tema_id,),
                )
                ficha_disponible = bool(cur.fetchone()[0])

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
                        r.opciones,
                        r.slug,
                        r.grupo_variacion_id,
                        r.es_variacion
                    FROM public.reactivos r
                    INNER JOIN public.examenes_admision e ON e.id = r.examen_referencia_id
                    INNER JOIN public.instituciones i ON i.id = e.institucion_id
                    WHERE r.tema_id = %s
                      AND r.estado = 'publicado'
                    ORDER BY r.es_variacion ASC, r.slug ASC
                    """,
                    (req.tema_id,),
                )
                rows = seleccionar_reactivos_sin_repeticion(
                    cur.fetchall(),
                    limite=req.limite,
                    enunciado_of=lambda r: str(r[6]),
                    grupo_of=lambda r: r[11],
                    slug_of=lambda r: str(r[10]),
                    es_variacion_of=lambda r: bool(r[12]),
                )
                if not rows:
                    return None

                reactivo_ids = [str(r[0]) for r in rows]
                cur.execute(
                    """
                    INSERT INTO public.practica_sesiones (
                        aspirante_id, bloque_id, tema_id, estado, reactivo_ids
                    )
                    VALUES (%s, %s, %s, 'en_curso', %s)
                    RETURNING id
                    """,
                    (aspirante_id, req.bloque_id, req.tema_id, Jsonb(reactivo_ids)),
                )
                sesion_id = cur.fetchone()[0]

                reactivos = [
                    ReactivoPracticaOut(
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
                    for r in rows
                ]
            conn.commit()

        return IniciarPracticaResponse(
            practica_sesion_id=sesion_id,
            tema_id=req.tema_id,
            tema_nombre=tema_nombre,
            bloque_id=req.bloque_id,
            ficha_disponible=ficha_disponible,
            reactivos=reactivos,
        )

    def _registrar_intento_in_tx(
        self,
        cur: psycopg.Cursor,
        aspirante_id: UUID,
        practica_sesion_id: UUID | None,
        req: IntentoPracticaRequest,
    ) -> IntentoPracticaResponse | None:
        cur.execute(
            """
            SELECT
                r.tema_id,
                r.respuesta_correcta,
                r.opciones,
                r.desarrollo_paso_a_paso_md,
                r.tiempo_objetivo_seg,
                t.materia_id,
                e.institucion_id
            FROM public.reactivos r
            INNER JOIN public.temas t ON t.id = r.tema_id
            INNER JOIN public.examenes_admision e ON e.id = r.examen_referencia_id
            WHERE r.id = %s
            """,
            (req.reactivo_id,),
        )
        rrow = cur.fetchone()
        if rrow is None:
            return None

        tema_id, correcta, opciones, desarrollo_md, tiempo_obj, materia_id, institucion_id = (
            rrow[0],
            str(rrow[1]).strip().upper(),
            rrow[2] or [],
            rrow[3],
            int(rrow[4]),
            rrow[5],
            rrow[6],
        )
        explicaciones = {
            str(opt["clave"]).strip().upper(): str(opt.get("explicacion_md", ""))
            for opt in opciones
        }
        elegida = normalizar_opcion_elegida(req.opcion_elegida)
        explicacion_elegida = explicaciones.get(elegida, "") if elegida is not None else ""
        explicacion_correcta = explicaciones.get(correcta, "")

        # Verificar idempotencia sobre (aspirante_id, client_intento_id)
        cur.execute(
            """
            SELECT id, es_correcto, atasco_tiempo, opcion_elegida
            FROM public.intentos
            WHERE aspirante_id = %s AND client_intento_id = %s
            """,
            (aspirante_id, req.client_intento_id),
        )
        existing = cur.fetchone()
        if existing is not None:
            existing_elegida = normalizar_opcion_elegida(existing[3])
            existing_explicacion_elegida = (
                explicaciones.get(existing_elegida, "") if existing_elegida is not None else ""
            )
            cur.execute(
                """
                SELECT nivel_dominio
                FROM public.dominio_temas
                WHERE aspirante_id = %s AND tema_id = %s
                """,
                (aspirante_id, tema_id),
            )
            drow = cur.fetchone()
            dominio_actual = float(drow[0]) if drow else 0.0
            entrada_error_id: UUID | None = None
            cur.execute("SELECT to_regclass('public.entradas_error')")
            has_err = cur.fetchone()
            if has_err and has_err[0] is not None and (not bool(existing[1]) or bool(existing[2])):
                cur.execute(
                    "SELECT id FROM public.entradas_error WHERE aspirante_id = %s AND reactivo_id = %s",
                    (aspirante_id, req.reactivo_id),
                )
                erow = cur.fetchone()
                if erow is not None:
                    entrada_error_id = erow[0]
            return IntentoPracticaResponse(
                intento_id=existing[0],
                client_intento_id=req.client_intento_id,
                ya_registrado=True,
                es_correcto=bool(existing[1]),
                atasco_tiempo=bool(existing[2]),
                respuesta_correcta=correcta,
                explicacion_elegida_md=existing_explicacion_elegida,
                explicacion_correcta_md=explicacion_correcta,
                desarrollo_paso_a_paso_md=desarrollo_md,
                dominio_tema_actualizado=dominio_actual,
                entrada_error_id=entrada_error_id,
            )

        es_correcto = elegida is not None and elegida == correcta
        atasco = es_atasco_tiempo(
            es_correcto=es_correcto,
            tiempo_activo_seg=req.tiempo_activo_seg,
            tiempo_objetivo_seg=tiempo_obj,
        )

        cur.execute(
            """
            INSERT INTO public.intentos (
                client_intento_id,
                aspirante_id,
                practica_sesion_id,
                reactivo_id,
                tema_id,
                origen_sesion,
                opcion_elegida,
                es_correcto,
                tiempo_activo_seg,
                atasco_tiempo
            )
            VALUES (%s, %s, %s, %s, %s, 'practica', %s, %s, %s, %s)
            RETURNING id
            """,
            (
                req.client_intento_id,
                aspirante_id,
                practica_sesion_id,
                req.reactivo_id,
                tema_id,
                elegida,
                es_correcto,
                req.tiempo_activo_seg,
                atasco,
            ),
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

        # Captura automática en Cuaderno de errores ante fallo o atasco_tiempo
        captured_error_id: UUID | None = None
        if not es_correcto or atasco:
            cur.execute("SELECT to_regclass('public.entradas_error')")
            has_err_table = cur.fetchone()
            if has_err_table and has_err_table[0] is not None:
                auto_razon = razon_automatica_error(opcion_elegida=elegida, atasco_tiempo=atasco)
                cur.execute(
                    """
                    INSERT INTO public.entradas_error (
                        aspirante_id,
                        reactivo_id,
                        tema_id,
                        materia_id,
                        institucion_id,
                        ultimo_intento_id,
                        origen,
                        estado,
                        razon,
                        veces_fallado,
                        ultimo_fallo_at,
                        elegible_repaso_at,
                        superada_at
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, 'practica', 'pendiente', %s,
                        1, now(), now() + interval '24 hours', NULL
                    )
                    ON CONFLICT (aspirante_id, reactivo_id) DO UPDATE SET
                        ultimo_intento_id = EXCLUDED.ultimo_intento_id,
                        estado = 'pendiente',
                        razon = COALESCE(EXCLUDED.razon, public.entradas_error.razon),
                        veces_fallado = public.entradas_error.veces_fallado + 1,
                        ultimo_fallo_at = now(),
                        elegible_repaso_at = now() + interval '24 hours',
                        superada_at = NULL,
                        updated_at = now()
                    RETURNING id
                    """,
                    (
                        aspirante_id,
                        req.reactivo_id,
                        tema_id,
                        materia_id,
                        institucion_id,
                        intento_id,
                        auto_razon,
                    ),
                )
                captured_error_id = cur.fetchone()[0]

        return IntentoPracticaResponse(
            intento_id=intento_id,
            client_intento_id=req.client_intento_id,
            ya_registrado=False,
            es_correcto=es_correcto,
            atasco_tiempo=atasco,
            respuesta_correcta=correcta,
            explicacion_elegida_md=explicacion_elegida,
            explicacion_correcta_md=explicacion_correcta,
            desarrollo_paso_a_paso_md=desarrollo_md,
            dominio_tema_actualizado=dominio_nuevo,
            entrada_error_id=captured_error_id,
        )

    def registrar_intento_practica(
        self,
        aspirante_id: UUID,
        practica_sesion_id: UUID,
        req: IntentoPracticaRequest,
    ) -> IntentoPracticaResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM public.practica_sesiones WHERE id = %s AND aspirante_id = %s",
                    (practica_sesion_id, aspirante_id),
                )
                if cur.fetchone() is None:
                    return None
                res = self._registrar_intento_in_tx(cur, aspirante_id, practica_sesion_id, req)
            conn.commit()
        return res

    def sincronizar_intentos_practica(
        self,
        aspirante_id: UUID,
        req: SincronizarIntentosRequest,
    ) -> SincronizarIntentosResponse:
        resultados: list[IntentoPracticaResponse] = []
        sincronizados = 0
        duplicados = 0
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                for item in req.intentos:
                    single_req = IntentoPracticaRequest(
                        client_intento_id=item.client_intento_id,
                        reactivo_id=item.reactivo_id,
                        opcion_elegida=item.opcion_elegida,
                        tiempo_activo_seg=item.tiempo_activo_seg,
                    )
                    res = self._registrar_intento_in_tx(
                        cur, aspirante_id, item.practica_sesion_id, single_req
                    )
                    if res is None:
                        continue
                    resultados.append(res)
                    if res.ya_registrado:
                        duplicados += 1
                    else:
                        sincronizados += 1
            conn.commit()
        return SincronizarIntentosResponse(
            sincronizados=sincronizados,
            duplicados_omitidos=duplicados,
            resultados=resultados,
        )

    def cerrar_practica(
        self,
        aspirante_id: UUID,
        practica_sesion_id: UUID,
        req: CerrarPracticaRequest,
    ) -> CerrarPracticaResponse | None:
        nuevo_estado = "completada" if req.completada else "cerrada_parcial"
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.practica_sesiones
                    SET estado = %s, cerrada_at = now()
                    WHERE id = %s AND aspirante_id = %s
                    RETURNING id, bloque_id, tema_id
                    """,
                    (nuevo_estado, practica_sesion_id, aspirante_id),
                )
                srow = cur.fetchone()
                if srow is None:
                    return None
                bloque_id, tema_id = srow[1], srow[2]

                cur.execute(
                    """
                    SELECT
                        COUNT(*),
                        COALESCE(SUM(tiempo_activo_seg), 0),
                        COUNT(*) FILTER (WHERE es_correcto),
                        BOOL_OR(atasco_tiempo)
                    FROM public.intentos
                    WHERE practica_sesion_id = %s
                    """,
                    (practica_sesion_id,),
                )
                cnt_row = cur.fetchone()
                intentos_guardados = int(cnt_row[0])
                duracion_min = max(1, round(int(cnt_row[1]) / 60))
                aciertos_sesion = int(cnt_row[2])
                tuvo_atasco = bool(cnt_row[3]) if cnt_row[3] is not None else False

                if req.completada and intentos_guardados > 0 and hasattr(self, "_evaluar_cierre_patrones_in_tx"):
                    precision = aciertos_sesion / intentos_guardados
                    self._evaluar_cierre_patrones_in_tx(  # type: ignore[attr-defined]
                        cur,
                        aspirante_id,
                        tema_id,
                        precision=precision,
                        tuvo_atasco=tuvo_atasco,
                    )

                bloque_completado = False
                if req.completada and bloque_id is not None:
                    cur.execute(
                        """
                        UPDATE public.bloques_estudio
                        SET estado = 'completado', updated_at = now()
                        WHERE id = %s AND aspirante_id = %s
                        """,
                        (bloque_id, aspirante_id),
                    )
                    bloque_completado = cur.rowcount > 0
                    cur.execute(
                        """
                        INSERT INTO public.sesiones_estudio (
                            aspirante_id, bloque_id, tema_id, tipo, duracion_real_minutos
                        )
                        VALUES (%s, %s, %s, 'practica', %s)
                        """,
                        (aspirante_id, bloque_id, tema_id, duracion_min),
                    )
            conn.commit()
        return CerrarPracticaResponse(
            practica_sesion_id=practica_sesion_id,
            estado=nuevo_estado,
            intentos_guardados=intentos_guardados,
            bloque_completado=bloque_completado,
        )

    def reportar_reactivo(
        self,
        aspirante_id: UUID,
        reactivo_id: UUID,
        req: ReportarReactivoRequest,
    ) -> ReportarReactivoResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.reactivos
                    SET estado = 'cuarentena', updated_at = now()
                    WHERE id = %s
                    RETURNING id
                    """,
                    (reactivo_id,),
                )
                if cur.fetchone() is None:
                    return None

                cur.execute(
                    """
                    INSERT INTO public.reportes_reactivo (reactivo_id, aspirante_id, motivo)
                    VALUES (%s, %s, %s)
                    RETURNING id
                    """,
                    (reactivo_id, aspirante_id, req.motivo.strip()),
                )
                reporte_id = cur.fetchone()[0]
            conn.commit()
        return ReportarReactivoResponse(
            reporte_id=reporte_id,
            reactivo_id=reactivo_id,
            estado_reactivo="cuarentena",
        )
