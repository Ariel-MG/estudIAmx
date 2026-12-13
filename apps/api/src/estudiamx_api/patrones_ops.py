from __future__ import annotations

from datetime import date
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from estudiamx_api.patrones import (
    EntradaErrorSnapshot,
    detectar_patrones_desde_entradas,
    evaluar_resolucion_patron,
)
from estudiamx_api.schemas import (
    ConfirmarRevisionResponse,
    MicroAjusteResponse,
    PatronesYReajustesResponse,
    PatronFalloOut,
    PlanConCalendarioResponse,
    ReajustePlanOut,
)


def _row_to_patron(row: tuple) -> PatronFalloOut:
    return PatronFalloOut(
        id=row[0],
        tema_id=row[1],
        tema_nombre=row[2],
        materia_id=row[3],
        materia_nombre=row[4],
        razon=row[5],
        alcance=row[6],
        estado=row[7],
        conteo_errores=int(row[8]),
        intervencion_tipo=row[9],
        intervencion_texto=row[10],
        practicas_exitosas_consecutivas=int(row[11]),
        detectado_at=row[12],
        resuelto_at=row[13],
    )


def _row_to_reajuste(row: tuple) -> ReajustePlanOut:
    return ReajustePlanOut(
        id=row[0],
        plan_id=row[1],
        tipo=row[2],
        estado=row[3],
        resumen_lineas=row[4],
        cambios_propuestos=dict(row[5] or {}),
        created_at=row[6],
        resuelto_at=row[7],
    )


class PostgresPatronesOpsMixin:
    """Operaciones de Patrones de fallo, intervenciones y reajuste en dos velocidades (Ticket 13)."""

    _pool: ConnectionPool

    def _sincronizar_patrones_in_tx(self, cur: psycopg.Cursor, aspirante_id: UUID) -> None:
        cur.execute("SELECT to_regclass('public.patrones_fallo')")
        has_tbl = cur.fetchone()
        if not has_tbl or has_tbl[0] is None:
            return

        cur.execute(
            """
            SELECT tema_id, materia_id, razon
            FROM public.entradas_error
            WHERE aspirante_id = %s
              AND razon IS NOT NULL
              AND ultimo_fallo_at >= now() - interval '21 days'
            """,
            (aspirante_id,),
        )
        snapshots = [
            EntradaErrorSnapshot(tema_id=r[0], materia_id=r[1], razon=r[2])
            for r in cur.fetchall()
        ]
        detectados = detectar_patrones_desde_entradas(snapshots)

        for pat in detectados:
            cur.execute(
                """
                SELECT id
                FROM public.patrones_fallo
                WHERE aspirante_id = %s
                  AND alcance = %s
                  AND materia_id = %s
                  AND razon = %s
                  AND tema_id IS NOT DISTINCT FROM %s
                  AND estado = 'activo'
                LIMIT 1
                """,
                (aspirante_id, pat.alcance, pat.materia_id, pat.razon, pat.tema_id),
            )
            existing = cur.fetchone()
            if existing is not None:
                cur.execute(
                    """
                    UPDATE public.patrones_fallo
                    SET conteo_errores = %s,
                        intervencion_tipo = %s,
                        intervencion_texto = %s,
                        updated_at = now()
                    WHERE id = %s
                    """,
                    (pat.conteo_errores, pat.intervencion_tipo, pat.intervencion_texto, existing[0]),
                )
            else:
                cur.execute(
                    """
                    INSERT INTO public.patrones_fallo (
                        aspirante_id, tema_id, materia_id, razon, alcance, estado,
                        conteo_errores, intervencion_tipo, intervencion_texto
                    )
                    VALUES (%s, %s, %s, %s, %s, 'activo', %s, %s, %s)
                    """,
                    (
                        aspirante_id,
                        pat.tema_id,
                        pat.materia_id,
                        pat.razon,
                        pat.alcance,
                        pat.conteo_errores,
                        pat.intervencion_tipo,
                        pat.intervencion_texto,
                    ),
                )

    def _evaluar_cierre_patrones_in_tx(
        self,
        cur: psycopg.Cursor,
        aspirante_id: UUID,
        tema_id: UUID,
        *,
        precision: float,
        tuvo_atasco: bool,
    ) -> None:
        cur.execute("SELECT to_regclass('public.patrones_fallo')")
        has_tbl = cur.fetchone()
        if not has_tbl or has_tbl[0] is None:
            return

        cur.execute("SELECT materia_id FROM public.temas WHERE id = %s", (tema_id,))
        mrow = cur.fetchone()
        if mrow is None:
            return
        materia_id = mrow[0]

        cur.execute(
            """
            SELECT id, practicas_exitosas_consecutivas
            FROM public.patrones_fallo
            WHERE aspirante_id = %s
              AND estado = 'activo'
              AND (tema_id = %s OR (tema_id IS NULL AND materia_id = %s))
            """,
            (aspirante_id, tema_id, materia_id),
        )
        for pid, prev_count in cur.fetchall():
            nuevo_conteo, resuelto = evaluar_resolucion_patron(
                practicas_previas=int(prev_count),
                precision_practica=precision,
                tuvo_atasco=tuvo_atasco,
            )
            if resuelto:
                cur.execute(
                    """
                    UPDATE public.patrones_fallo
                    SET estado = 'resuelto',
                        practicas_exitosas_consecutivas = %s,
                        resuelto_at = now(),
                        updated_at = now()
                    WHERE id = %s
                    """,
                    (nuevo_conteo, pid),
                )
            else:
                cur.execute(
                    """
                    UPDATE public.patrones_fallo
                    SET practicas_exitosas_consecutivas = %s,
                        updated_at = now()
                    WHERE id = %s
                    """,
                    (nuevo_conteo, pid),
                )

    def get_patrones_y_reajustes(self, aspirante_id: UUID) -> PatronesYReajustesResponse:
        self.cerrar_simulacros_vencidos(aspirante_id)  # type: ignore[attr-defined]
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                self._sincronizar_patrones_in_tx(cur, aspirante_id)

                cur.execute(
                    """
                    SELECT
                        pf.id, pf.tema_id, t.nombre, pf.materia_id, m.nombre,
                        pf.razon, pf.alcance, pf.estado, pf.conteo_errores,
                        pf.intervencion_tipo, pf.intervencion_texto,
                        pf.practicas_exitosas_consecutivas, pf.detectado_at, pf.resuelto_at
                    FROM public.patrones_fallo pf
                    INNER JOIN public.materias m ON m.id = pf.materia_id
                    LEFT JOIN public.temas t ON t.id = pf.tema_id
                    WHERE pf.aspirante_id = %s
                    ORDER BY pf.detectado_at DESC
                    """,
                    (aspirante_id,),
                )
                all_patrones = [_row_to_patron(r) for r in cur.fetchall()]
                activos = [p for p in all_patrones if p.estado == "activo"]
                resueltos = [p for p in all_patrones if p.estado == "resuelto"]

                cur.execute(
                    """
                    SELECT id, plan_id, tipo, estado, resumen_lineas, cambios_propuestos, created_at, resuelto_at
                    FROM public.reajustes_plan
                    WHERE aspirante_id = %s AND tipo = 'micro_semanal'
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    (aspirante_id,),
                )
                mrow = cur.fetchone()
                ultimo_micro = _row_to_reajuste(mrow) if mrow else None

                cur.execute(
                    """
                    SELECT id, plan_id, tipo, estado, resumen_lineas, cambios_propuestos, created_at, resuelto_at
                    FROM public.reajustes_plan
                    WHERE aspirante_id = %s
                      AND tipo = 'revision_estructural'
                      AND estado = 'pendiente_confirmacion'
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    (aspirante_id,),
                )
                rrow = cur.fetchone()
                rev_pendiente = _row_to_reajuste(rrow) if rrow else None
            conn.commit()

        return PatronesYReajustesResponse(
            patrones_activos=activos,
            patrones_resueltos=resueltos,
            ultimo_micro_ajuste=ultimo_micro,
            revision_estructural_pendiente=rev_pendiente,
        )

    def ejecutar_micro_ajuste_semanal(self, aspirante_id: UUID) -> MicroAjusteResponse | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                self._sincronizar_patrones_in_tx(cur, aspirante_id)

                cur.execute(
                    "SELECT COUNT(*) FROM public.patrones_fallo WHERE aspirante_id = %s AND estado = 'activo'",
                    (aspirante_id,),
                )
                patrones_activos = int(cur.fetchone()[0])

                regenerated: PlanConCalendarioResponse | None = self._generate_and_save_plan_in_tx(  # type: ignore[attr-defined]
                    cur, aspirante_id, hoy=date.today()
                )
                if regenerated is None:
                    return None

                resumen = (
                    f"Micro-ajuste semanal aplicado con {patrones_activos} patrones activos. "
                    "Se priorizaron temas con menor dominio respetando prerrequisitos y rotación espaciada."
                )
                cur.execute(
                    """
                    INSERT INTO public.reajustes_plan (
                        aspirante_id, plan_id, tipo, estado, resumen_lineas, cambios_propuestos, resuelto_at
                    )
                    VALUES (%s, %s, 'micro_semanal', 'aplicado', %s, %s, now())
                    RETURNING id, plan_id, tipo, estado, resumen_lineas, cambios_propuestos, created_at, resuelto_at
                    """,
                    (
                        aspirante_id,
                        regenerated.plan.id,
                        resumen,
                        Jsonb({"patrones_activos": patrones_activos, "rotacion_espaciada": True}),
                    ),
                )
                reajuste = _row_to_reajuste(cur.fetchone())
            conn.commit()

        return MicroAjusteResponse(reajuste=reajuste, calendario=regenerated.calendario)

    def proponer_revision_estructural(self, aspirante_id: UUID) -> ReajustePlanOut | None:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                self._sincronizar_patrones_in_tx(cur, aspirante_id)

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
                if prow is None:
                    return None
                plan_id = prow[0]

                cur.execute(
                    "SELECT COUNT(*) FROM public.patrones_fallo WHERE aspirante_id = %s AND estado = 'activo'",
                    (aspirante_id,),
                )
                activos = int(cur.fetchone()[0])

                resumen = (
                    f"Propuesta de revisión estructural (~4 semanas): {activos} patrones activos detectados. "
                    "Reequilibrar bloques largos hacia materias con mayor brecha requiere tu confirmación."
                )
                cambios = {
                    "patrones_activos": activos,
                    "accion_sugerida": "reequilibrar_fases_y_bloques_largos",
                }
                cur.execute(
                    """
                    INSERT INTO public.reajustes_plan (
                        aspirante_id, plan_id, tipo, estado, resumen_lineas, cambios_propuestos
                    )
                    VALUES (%s, %s, 'revision_estructural', 'pendiente_confirmacion', %s, %s)
                    RETURNING id, plan_id, tipo, estado, resumen_lineas, cambios_propuestos, created_at, resuelto_at
                    """,
                    (aspirante_id, plan_id, resumen, Jsonb(cambios)),
                )
                reajuste = _row_to_reajuste(cur.fetchone())
            conn.commit()
        return reajuste

    def confirmar_revision_estructural(
        self, aspirante_id: UUID, reajuste_id: UUID, *, confirmar: bool
    ) -> ConfirmarRevisionResponse | None:
        nuevo_estado = "confirmado" if confirmar else "descartado"
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE public.reajustes_plan
                    SET estado = %s, resuelto_at = now()
                    WHERE id = %s
                      AND aspirante_id = %s
                      AND tipo = 'revision_estructural'
                    RETURNING id, plan_id, tipo, estado, resumen_lineas, cambios_propuestos, created_at, resuelto_at
                    """,
                    (nuevo_estado, reajuste_id, aspirante_id),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                reajuste = _row_to_reajuste(row)

                regenerated: PlanConCalendarioResponse | None = None
                if confirmar:
                    regenerated = self._generate_and_save_plan_in_tx(  # type: ignore[attr-defined]
                        cur, aspirante_id, hoy=date.today(), estado_plan="calibrado"
                    )
                else:
                    regenerated = self._load_plan_y_calendario(cur, aspirante_id)  # type: ignore[attr-defined]
            conn.commit()

        return ConfirmarRevisionResponse(
            reajuste=reajuste,
            plan=regenerated.plan if regenerated else None,
            calendario=regenerated.calendario if regenerated else None,
        )
