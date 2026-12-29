# ruff: noqa: F811
from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient

from test_calendario_diagnostico import (
    CARRERA_INBAL_AV,
    CARRERA_UNAM_AV,
    MATERIA_FISICA,
    MATERIA_MATEMATICAS,
    _make_token,
    migrated_wave5_db,  # noqa: F401
    wave5_client,  # noqa: F401
    wave5_postgres_dsn,  # noqa: F401
)


def _entrevista_payload() -> dict:
    return {
        "cuota_practica_semanal_min": 90,
        "promedio_bachillerato": 9.0,
        "contexto_abierto": "Prueba de rotación de calendario semanal",
        "objetivos": [
            {
                "carrera_id": CARRERA_UNAM_AV,
                "prioridad": "principal",
                "estado": "activo",
                "fecha_examen_estimada": (date.today() + timedelta(weeks=18)).isoformat(),
            },
            {
                "carrera_id": CARRERA_INBAL_AV,
                "prioridad": "secundario",
                "estado": "activo",
                "fecha_examen_estimada": (date.today() + timedelta(weeks=22)).isoformat(),
            },
        ],
        "disponibilidad": [
            {"dia_semana": 0, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 1, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 2, "tipo_ranura": "corta", "duracion_minutos": 25, "cantidad_ranuras": 1},
            {"dia_semana": 4, "tipo_ranura": "larga", "duracion_minutos": 60, "cantidad_ranuras": 1},
            {"dia_semana": 5, "tipo_ranura": "larga", "duracion_minutos": 90, "cantidad_ranuras": 1},
        ],
        "autopercepcion": [
            {"materia_id": MATERIA_MATEMATICAS, "nivel": "en_cero"},
            {"materia_id": MATERIA_FISICA, "nivel": "regular"},
        ],
    }


def _crear_aspirante_con_plan(
    client: TestClient, dsn: str
) -> tuple[str, dict[str, str], dict]:
    asp_id = str(uuid4())
    email = f"rollover.{uuid4().hex[:10]}@ejemplo.mx"
    with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO public.pilot_whitelist (email, active)
            VALUES (%s, true)
            ON CONFLICT DO NOTHING
            """,
            (email,),
        )
    headers = {"Authorization": f"Bearer {_make_token(asp_id, email)}"}
    resp = client.put("/api/v1/entrevista", headers=headers, json=_entrevista_payload())
    assert resp.status_code == 200
    plan_resp = client.get("/api/v1/plan", headers=headers)
    assert plan_resp.status_code == 200
    return asp_id, headers, plan_resp.json()


def test_get_plan_avanza_semana_calendario_aunque_pasaron_menos_de_7_dias(
    wave5_client: TestClient, migrated_wave5_db: str
) -> None:
    """Prueba A (bug de Marianita): calendario en semana anterior creado hace solo 4 días,
    lunes completado y resto planeado. Al abrir GET /api/v1/plan debe avanzar a lunes_actual,
    marcar omitidos los planeados pasados, preservar el lunes completado y generar bloques
    planeados de la semana actual."""
    asp_id, headers, plan_inicial = _crear_aspirante_con_plan(wave5_client, migrated_wave5_db)

    hoy = date.today()
    lunes_actual = hoy - timedelta(days=hoy.weekday())
    lunes_pasado = lunes_actual - timedelta(days=7)
    cal_viejo_id = plan_inicial["calendario"]["id"]

    # Mover el calendario inicial a la semana pasada y simular que el plan se creó hace 4 días (<7d).
    # Además marcar el bloque de lunes (dia_semana = 0) como completado y dejar el resto planeado.
    with psycopg.connect(migrated_wave5_db) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE public.planes_estudio
                SET created_at = now() - interval '4 days',
                    fecha_inicio = %s
                WHERE aspirante_id = %s
                """,
                (lunes_pasado, asp_id),
            )
            cur.execute(
                """
                UPDATE public.calendarios_semanales
                SET semana_inicio = %s,
                    created_at = now() - interval '4 days'
                WHERE id = %s
                """,
                (lunes_pasado, cal_viejo_id),
            )
            cur.execute(
                """
                UPDATE public.bloques_estudio
                SET fecha = fecha - interval '7 days'
                WHERE calendario_id = %s
                """,
                (cal_viejo_id,),
            )
            cur.execute(
                """
                UPDATE public.bloques_estudio
                SET estado = 'completado'
                WHERE calendario_id = %s AND dia_semana = 0
                RETURNING id
                """,
                (cal_viejo_id,),
            )
            lunes_completados = [r[0] for r in cur.fetchall()]
            assert len(lunes_completados) >= 1
        conn.commit()

    # Al consultar el plan hoy, debe rotar automáticamente a la semana actual.
    resp = wave5_client.get("/api/v1/plan", headers=headers)
    assert resp.status_code == 200
    data = resp.json()

    cal_nuevo = data["calendario"]
    assert cal_nuevo["semana_inicio"] == lunes_actual.isoformat()
    assert cal_nuevo["id"] != cal_viejo_id
    assert len(cal_nuevo["bloques"]) >= 1
    for bloque in cal_nuevo["bloques"]:
        fecha_b = date.fromisoformat(bloque["fecha"])
        assert lunes_actual <= fecha_b <= lunes_actual + timedelta(days=6)
        assert bloque["estado"] == "planeado"

    # Verificar en BD que la semana vieja conservó el lunes completado y omitió el resto.
    with psycopg.connect(migrated_wave5_db) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT dia_semana, estado
            FROM public.bloques_estudio
            WHERE calendario_id = %s
            ORDER BY dia_semana ASC, orden ASC
            """,
            (cal_viejo_id,),
        )
        viejos = cur.fetchall()
    assert any(dia == 0 and estado == "completado" for dia, estado in viejos)
    assert all(estado == "omitido" for dia, estado in viejos if dia > 0)
    assert not any(estado == "planeado" for _, estado in viejos)


def test_aplicar_anti_deuda_avanza_semana_cuando_fecha_ref_esta_en_semana_siguiente(
    wave5_client: TestClient, migrated_wave5_db: str
) -> None:
    """Prueba B: POST /api/v1/calendario/aplicar-anti-deuda con fecha_referencia en la semana
    siguiente marca bloques_omitidos >= 1, conserva pausa_larga_detectada y devuelve el calendario
    avanzado a lunes_ref."""
    _asp_id, headers, _plan_inicial = _crear_aspirante_con_plan(wave5_client, migrated_wave5_db)

    hoy = date.today()
    lunes_actual = hoy - timedelta(days=hoy.weekday())
    fecha_ref = lunes_actual + timedelta(days=8)  # Martes de la semana siguiente (8 días >= 7)
    lunes_ref = fecha_ref - timedelta(days=fecha_ref.weekday())

    resp = wave5_client.post(
        "/api/v1/calendario/aplicar-anti-deuda",
        headers=headers,
        json={"fecha_referencia": fecha_ref.isoformat()},
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["bloques_omitidos"] >= 1
    assert body["pausa_larga_detectada"] is True
    assert body["calendario"]["semana_inicio"] == lunes_ref.isoformat()
    assert len(body["calendario"]["bloques"]) >= 1
    for bloque in body["calendario"]["bloques"]:
        fecha_b = date.fromisoformat(bloque["fecha"])
        assert lunes_ref <= fecha_b <= lunes_ref + timedelta(days=6)
        assert bloque["estado"] == "planeado"


def test_get_plan_es_idempotente_dentro_de_la_misma_semana(
    wave5_client: TestClient, migrated_wave5_db: str
) -> None:
    """Prueba C: llamar GET /api/v1/plan dos veces en la misma semana no recrea bloques
    ni duplica filas de micro_semanal en reajustes_plan."""
    asp_id, headers, plan_inicial = _crear_aspirante_con_plan(wave5_client, migrated_wave5_db)

    hoy = date.today()
    lunes_actual = hoy - timedelta(days=hoy.weekday())
    lunes_pasado = lunes_actual - timedelta(days=7)
    cal_viejo_id = plan_inicial["calendario"]["id"]

    # Forzar un rollover inicial para que exista un micro_semanal en la semana actual.
    with psycopg.connect(migrated_wave5_db) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE public.planes_estudio
                SET created_at = now() - interval '3 days'
                WHERE aspirante_id = %s
                """,
                (asp_id,),
            )
            cur.execute(
                """
                UPDATE public.calendarios_semanales
                SET semana_inicio = %s
                WHERE id = %s
                """,
                (lunes_pasado, cal_viejo_id),
            )
            cur.execute(
                """
                UPDATE public.bloques_estudio
                SET fecha = fecha - interval '7 days'
                WHERE calendario_id = %s
                """,
                (cal_viejo_id,),
            )
        conn.commit()

    primera = wave5_client.get("/api/v1/plan", headers=headers)
    assert primera.status_code == 200
    cal_1 = primera.json()["calendario"]
    assert cal_1["semana_inicio"] == lunes_actual.isoformat()

    with psycopg.connect(migrated_wave5_db) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM public.reajustes_plan
            WHERE aspirante_id = %s AND tipo = 'micro_semanal'
            """,
            (asp_id,),
        )
        reajustes_despues_de_primera = int(cur.fetchone()[0])

    segunda = wave5_client.get("/api/v1/plan", headers=headers)
    assert segunda.status_code == 200
    cal_2 = segunda.json()["calendario"]

    with psycopg.connect(migrated_wave5_db) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM public.reajustes_plan
            WHERE aspirante_id = %s AND tipo = 'micro_semanal'
            """,
            (asp_id,),
        )
        reajustes_despues_de_segunda = int(cur.fetchone()[0])

    assert cal_2["id"] == cal_1["id"]
    assert [b["id"] for b in cal_2["bloques"]] == [b["id"] for b in cal_1["bloques"]]
    assert reajustes_despues_de_primera == 1
    assert reajustes_despues_de_segunda == reajustes_despues_de_primera
