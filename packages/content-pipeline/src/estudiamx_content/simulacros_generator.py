"""Generador idempotente del seed SQL de Simulacros completos Ola 1 (0011)."""

from __future__ import annotations

import argparse
from pathlib import Path

from estudiamx_content.auditor import AuditorIA
from estudiamx_content.catalog import (
    EXAMENES_OLA_1,
    MATERIAS_IDS,
    TEMAS_SIMULACROS_EXTRA,
    TODOS_LOS_TEMAS,
)
from estudiamx_content.generator import (
    _sql_jsonb,
    _sql_literal,
    _uuid_determinista,
    verificar_corpus_ola_1,
)
from estudiamx_content.human_review import ManifiestoCuarentena
from estudiamx_content.models import ReactivoDraft
from estudiamx_content.wave1_simulacros_exactas import obtener_reactivos_simulacros_exactas
from estudiamx_content.wave1_simulacros_verbales import obtener_reactivos_simulacros_verbales


def obtener_reactivos_simulacros_ola_1() -> list[ReactivoDraft]:
    """Devuelve el corpus adicional de reactivos verificados para Simulacros completos."""
    return [
        *obtener_reactivos_simulacros_exactas(),
        *obtener_reactivos_simulacros_verbales(),
    ]


def generar_sql_seed_simulacros_ola_1(
    reactivos: list[ReactivoDraft] | None = None,
    *,
    auditor: AuditorIA | None = None,
    manifiesto: ManifiestoCuarentena | None = None,
) -> str:
    """Genera el script SQL aditivo e idempotente 0011_seed_simulacros_ola_1.sql."""
    items = reactivos if reactivos is not None else obtener_reactivos_simulacros_ola_1()
    verificados = verificar_corpus_ola_1(
        items,
        auditor=auditor,
        revisor_humano="desarrollador-piloto-simulacros-ola1",
        manifiesto=manifiesto,
    )

    lineas: list[str] = [
        "-- 0011_seed_simulacros_ola_1.sql",
        "-- Seed aditivo e idempotente para completar el banco global de Simulacros Ola 1.",
        "-- Verificado en 3 capas (SymPy + Auditor IA independiente + Muestreo humano).",
        "-- Aislamiento estricto: 100% reactivos propios (origen = 'propio_verificado').",
        "",
        "-- ---------------------------------------------------------------------------",
        "-- 1. Temas canónicos complementarios para cubrir todas las Materias de Simulacros",
        "-- ---------------------------------------------------------------------------",
        "INSERT INTO public.temas (id, materia_id, slug, nombre, orden)",
        "VALUES",
    ]

    tema_rows: list[str] = []
    for tema in sorted(TEMAS_SIMULACROS_EXTRA.values(), key=lambda t: t.id):
        materia_id = MATERIAS_IDS[tema.materia_slug]
        tema_rows.append(
            "    ("
            f"{_sql_literal(tema.id)}, "
            f"{_sql_literal(materia_id)}, "
            f"{_sql_literal(tema.slug)}, "
            f"{_sql_literal(tema.nombre)}, "
            "1)"
        )
    lineas.append(",\n".join(tema_rows))
    lineas.extend(
        [
            "ON CONFLICT (id) DO UPDATE SET",
            "    nombre = EXCLUDED.nombre,",
            "    orden = EXCLUDED.orden;",
            "",
            "-- ---------------------------------------------------------------------------",
            "-- 2. Grupos de variaciones equivalentes para banco de Simulacros",
            "-- ---------------------------------------------------------------------------",
            "INSERT INTO public.grupos_variacion (id, tema_id, concepto_clave)",
            "VALUES",
        ]
    )

    grupos_unicos: dict[tuple[str, str], str] = {}
    for r in verificados:
        llave = (r.tema_slug, r.concepto_clave)
        if llave not in grupos_unicos:
            grupos_unicos[llave] = _uuid_determinista("sim-grupo", f"{r.tema_slug}:{r.concepto_clave}")

    grupo_rows: list[str] = []
    for (tema_slug, concepto_clave), grupo_id in sorted(grupos_unicos.items()):
        tema = TODOS_LOS_TEMAS[tema_slug]
        grupo_rows.append(
            f"    ({_sql_literal(grupo_id)}, {_sql_literal(tema.id)}, {_sql_literal(concepto_clave)})"
        )
    lineas.append(",\n".join(grupo_rows))
    lineas.extend(
        [
            "ON CONFLICT (tema_id, concepto_clave) DO UPDATE SET",
            "    concepto_clave = EXCLUDED.concepto_clave;",
            "",
            "-- ---------------------------------------------------------------------------",
            "-- 3. Reactivos verificados de Simulacros completos (UNAM, IPN, UAM CAD, INBAL)",
            "-- ---------------------------------------------------------------------------",
            "INSERT INTO public.reactivos",
            "    (id, slug, tema_id, examen_referencia_id, grupo_variacion_id, es_variacion, enunciado_md, estimulo_tipo, estimulo_contenido, opciones, respuesta_correcta, desarrollo_paso_a_paso_md, tiempo_objetivo_seg, origen, estado, verificacion_metadata)",
            "VALUES",
        ]
    )

    reactivo_rows: list[str] = []
    for r in sorted(verificados, key=lambda x: x.slug):
        tema = TODOS_LOS_TEMAS[r.tema_slug]
        examen = EXAMENES_OLA_1[r.examen_slug]
        grupo_id = grupos_unicos[(r.tema_slug, r.concepto_clave)]
        reactivo_id = _uuid_determinista("sim-reactivo", r.slug)
        opciones_json = [opt.model_dump() for opt in r.opciones]
        es_var_sql = "true" if r.es_variacion else "false"
        reactivo_rows.append(
            "    ("
            f"{_sql_literal(reactivo_id)}, "
            f"{_sql_literal(r.slug)}, "
            f"{_sql_literal(tema.id)}, "
            f"{_sql_literal(examen.id)}, "
            f"{_sql_literal(grupo_id)}, "
            f"{es_var_sql}, "
            f"{_sql_literal(r.enunciado_md)}, "
            f"{_sql_literal(r.estimulo_tipo)}, "
            f"{_sql_literal(r.estimulo_contenido)}, "
            f"{_sql_jsonb(opciones_json)}, "
            f"{_sql_literal(r.respuesta_correcta)}, "
            f"{_sql_literal(r.desarrollo_paso_a_paso_md)}, "
            f"{r.tiempo_objetivo_seg}, "
            f"{_sql_literal(r.origen)}, "
            f"{_sql_literal(r.estado)}, "
            f"{_sql_jsonb(r.verificacion_metadata)}"
            ")"
        )
    lineas.append(",\n".join(reactivo_rows))
    lineas.extend(
        [
            "ON CONFLICT (slug) DO UPDATE SET",
            "    tema_id = EXCLUDED.tema_id,",
            "    examen_referencia_id = EXCLUDED.examen_referencia_id,",
            "    grupo_variacion_id = EXCLUDED.grupo_variacion_id,",
            "    es_variacion = EXCLUDED.es_variacion,",
            "    enunciado_md = EXCLUDED.enunciado_md,",
            "    estimulo_tipo = EXCLUDED.estimulo_tipo,",
            "    estimulo_contenido = EXCLUDED.estimulo_contenido,",
            "    opciones = EXCLUDED.opciones,",
            "    respuesta_correcta = EXCLUDED.respuesta_correcta,",
            "    desarrollo_paso_a_paso_md = EXCLUDED.desarrollo_paso_a_paso_md,",
            "    tiempo_objetivo_seg = EXCLUDED.tiempo_objetivo_seg,",
            "    origen = EXCLUDED.origen,",
            "    estado = EXCLUDED.estado,",
            "    verificacion_metadata = EXCLUDED.verificacion_metadata;",
            "",
        ]
    )
    return "\n".join(lineas)


def escribir_seed_simulacros_ola_1(output_path: Path) -> Path:
    sql = generar_sql_seed_simulacros_ola_1()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(sql, encoding="utf-8")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera el seed SQL idempotente de Simulacros completos Ola 1 (0011)."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[4]
        / "supabase"
        / "migrations"
        / "0011_seed_simulacros_ola_1.sql",
        help="Ruta de salida para 0011_seed_simulacros_ola_1.sql",
    )
    args = parser.parse_args()
    path = escribir_seed_simulacros_ola_1(args.output)
    print(f"Seed Simulacros Ola 1 generado en: {path}")


if __name__ == "__main__":
    main()
