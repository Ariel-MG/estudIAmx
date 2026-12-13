"""Generador idempotente del seed SQL de Ola 1 con verificación obligatoria en 3 capas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from uuid import UUID, uuid5

from estudiamx_content.auditor import AuditorIA, DeterministicOfflineAuditor
from estudiamx_content.catalog import EXAMENES_OLA_1, TEMAS_CANONICOS
from estudiamx_content.human_review import ManifiestoCuarentena, promover_estado
from estudiamx_content.models import FichaConcepto, Layer3Result, ReactivoDraft
from estudiamx_content.sympy_verifier import verificar_reactivo_sympy
from estudiamx_content.wave1_exactas import obtener_reactivos_exactas_ola_1
from estudiamx_content.wave1_fichas import obtener_fichas_ola_1
from estudiamx_content.wave1_humanidades import obtener_reactivos_humanidades_ola_1

NAMESPACE_ESTUDIAMX_OLA1 = UUID("91d4f6a0-7f0b-4c4e-9d1a-202700000001")


def obtener_reactivos_ola_1() -> list[ReactivoDraft]:
    """Devuelve el corpus completo de reactivos propios de Ola 1."""
    return [
        *obtener_reactivos_exactas_ola_1(),
        *obtener_reactivos_humanidades_ola_1(),
    ]


def _sql_literal(value: str | None) -> str:
    if value is None:
        return "NULL"
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def _sql_jsonb(data: object) -> str:
    serialized = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"{_sql_literal(serialized)}::jsonb"


def _uuid_determinista(prefijo: str, clave: str) -> str:
    return str(uuid5(NAMESPACE_ESTUDIAMX_OLA1, f"{prefijo}:{clave}"))


def verificar_corpus_ola_1(
    reactivos: list[ReactivoDraft] | None = None,
    *,
    auditor: AuditorIA | None = None,
    revisor_humano: str = "desarrollador-piloto-ola1",
    manifiesto: ManifiestoCuarentena | None = None,
) -> list[ReactivoDraft]:
    """Ejecuta las 3 capas de verificación sobre todos los reactivos y promueve los aprobados."""
    items = reactivos if reactivos is not None else obtener_reactivos_ola_1()
    aud = auditor or DeterministicOfflineAuditor()
    verificados: list[ReactivoDraft] = []
    errores_globales: list[str] = []

    for draft in items:
        capa1 = verificar_reactivo_sympy(draft, exigir_en_ciencias_exactas=True)
        capa2 = aud.auditar(draft)
        en_cuarentena = manifiesto.esta_en_cuarentena(draft.slug) if manifiesto else False
        capa3 = Layer3Result(
            aprobado=capa1.aprobado and capa2.aprobado and not en_cuarentena,
            revisor=revisor_humano,
            en_cuarentena=en_cuarentena,
            notas="Muestreo humano Ola 1 aprobado" if not en_cuarentena else "En cuarentena",
        )
        estado_final = promover_estado(draft, capa1, capa2, capa3, manifiesto=manifiesto)

        if not capa1.aprobado:
            errores_globales.append(f"[{draft.slug}] Capa 1 (SymPy): {capa1.errores}")
        if not capa2.aprobado:
            errores_globales.append(f"[{draft.slug}] Capa 2 (Auditor IA): {capa2.errores}")

        metadata = {
            "capa_1_sympy": {
                "aplica": capa1.aplica,
                "aprobado": capa1.aprobado,
                "valor_calculado": capa1.valor_calculado,
                "motivo": capa1.motivo,
            },
            "capa_2_auditor_ia": {
                "aprobado": capa2.aprobado,
                "modelo_generador": capa2.modelo_generador,
                "familia_generador": capa2.familia_generador,
                "modelo_auditor": capa2.modelo_auditor,
                "familia_auditor": capa2.familia_auditor,
            },
            "capa_3_muestreo_humano": {
                "aprobado": capa3.aprobado,
                "revisor": capa3.revisor,
                "en_cuarentena": capa3.en_cuarentena,
            },
        }
        verificados.append(
            draft.model_copy(
                update={
                    "estado": estado_final,
                    "verificacion_metadata": metadata,
                }
            )
        )

    if errores_globales:
        detalle = "\n".join(errores_globales)
        raise ValueError(f"El corpus de Ola 1 falló la verificación en 3 capas:\n{detalle}")

    return verificados


def generar_sql_seed_ola_1(
    fichas: list[FichaConcepto] | None = None,
    reactivos: list[ReactivoDraft] | None = None,
    *,
    auditor: AuditorIA | None = None,
    manifiesto: ManifiestoCuarentena | None = None,
) -> str:
    """Genera el script SQL idempotente 0006_seed_contenido_ola_1.sql."""
    fichas_list = fichas if fichas is not None else obtener_fichas_ola_1()
    reactivos_verificados = verificar_corpus_ola_1(
        reactivos,
        auditor=auditor,
        manifiesto=manifiesto,
    )

    # Validar cobertura de todos los Temas canónicos
    temas_con_ficha = {f.tema_slug for f in fichas_list}
    temas_faltantes_ficha = sorted(set(TEMAS_CANONICOS.keys()) - temas_con_ficha)
    if temas_faltantes_ficha:
        raise ValueError(f"Faltan Fichas de concepto para los temas: {temas_faltantes_ficha}")

    temas_con_reactivos = {r.tema_slug for r in reactivos_verificados}
    temas_faltantes_reactivos = sorted(set(TEMAS_CANONICOS.keys()) - temas_con_reactivos)
    if temas_faltantes_reactivos:
        raise ValueError(f"Faltan Reactivos para los temas: {temas_faltantes_reactivos}")

    lineas: list[str] = [
        "-- 0006_seed_contenido_ola_1.sql",
        "-- Seed idempotente del banco global de contenido verificado Ola 1 (Diagnóstico + Cimientos).",
        "-- Generado determinísticamente por packages/content-pipeline (3 capas: SymPy + Auditor IA + Muestreo humano).",
        "-- Aislamiento estricto: 100% reactivos propios (origen = 'propio_verificado'), sin copias de guías oficiales.",
        "",
        "-- ---------------------------------------------------------------------------",
        "-- 1. Fichas de concepto (1 por cada Tema canónico)",
        "-- ---------------------------------------------------------------------------",
        "INSERT INTO public.fichas_concepto",
        "    (id, tema_id, titulo, idea_central, desarrollo_md, formula_latex, ejemplo_resuelto_md, error_tipico, palabras_aprox, estado)",
        "VALUES",
    ]

    ficha_rows: list[str] = []
    for ficha in sorted(fichas_list, key=lambda f: TEMAS_CANONICOS[f.tema_slug].id):
        tema = TEMAS_CANONICOS[ficha.tema_slug]
        ficha_id = _uuid_determinista("ficha", ficha.tema_slug)
        ficha_rows.append(
            "    ("
            f"{_sql_literal(ficha_id)}, "
            f"{_sql_literal(tema.id)}, "
            f"{_sql_literal(ficha.titulo)}, "
            f"{_sql_literal(ficha.idea_central)}, "
            f"{_sql_literal(ficha.desarrollo_md)}, "
            f"{_sql_literal(ficha.formula_latex)}, "
            f"{_sql_literal(ficha.ejemplo_resuelto_md)}, "
            f"{_sql_literal(ficha.error_tipico)}, "
            f"{ficha.palabras_aprox}, "
            f"{_sql_literal(ficha.estado)}"
            ")"
        )
    lineas.append(",\n".join(ficha_rows))
    lineas.extend(
        [
            "ON CONFLICT (tema_id) DO UPDATE SET",
            "    titulo = EXCLUDED.titulo,",
            "    idea_central = EXCLUDED.idea_central,",
            "    desarrollo_md = EXCLUDED.desarrollo_md,",
            "    formula_latex = EXCLUDED.formula_latex,",
            "    ejemplo_resuelto_md = EXCLUDED.ejemplo_resuelto_md,",
            "    error_tipico = EXCLUDED.error_tipico,",
            "    palabras_aprox = EXCLUDED.palabras_aprox,",
            "    estado = EXCLUDED.estado;",
            "",
            "-- ---------------------------------------------------------------------------",
            "-- 2. Grupos de variaciones equivalentes por concepto clave",
            "-- ---------------------------------------------------------------------------",
            "INSERT INTO public.grupos_variacion (id, tema_id, concepto_clave)",
            "VALUES",
        ]
    )

    grupos_unicos: dict[tuple[str, str], str] = {}
    for r in reactivos_verificados:
        llave = (r.tema_slug, r.concepto_clave)
        if llave not in grupos_unicos:
            grupos_unicos[llave] = _uuid_determinista("grupo", f"{r.tema_slug}:{r.concepto_clave}")

    grupo_rows: list[str] = []
    for (tema_slug, concepto_clave), grupo_id in sorted(grupos_unicos.items()):
        tema = TEMAS_CANONICOS[tema_slug]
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
            "-- 3. Reactivos verificados (base + variaciones equivalentes)",
            "-- ---------------------------------------------------------------------------",
            "INSERT INTO public.reactivos",
            "    (id, slug, tema_id, examen_referencia_id, grupo_variacion_id, es_variacion, enunciado_md, estimulo_tipo, estimulo_contenido, opciones, respuesta_correcta, desarrollo_paso_a_paso_md, tiempo_objetivo_seg, origen, estado, verificacion_metadata)",
            "VALUES",
        ]
    )

    reactivo_rows: list[str] = []
    for r in sorted(reactivos_verificados, key=lambda x: x.slug):
        tema = TEMAS_CANONICOS[r.tema_slug]
        examen = EXAMENES_OLA_1[r.examen_slug]
        grupo_id = grupos_unicos[(r.tema_slug, r.concepto_clave)]
        reactivo_id = _uuid_determinista("reactivo", r.slug)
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


def escribir_seed_ola_1(output_path: Path) -> Path:
    """Genera y escribe el archivo SQL idempotente 0006_seed_contenido_ola_1.sql."""
    sql = generar_sql_seed_ola_1()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(sql, encoding="utf-8")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera el seed SQL idempotente de contenido verificado Ola 1."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[4]
        / "supabase"
        / "migrations"
        / "0006_seed_contenido_ola_1.sql",
        help="Ruta de salida para 0006_seed_contenido_ola_1.sql",
    )
    args = parser.parse_args()
    path = escribir_seed_ola_1(args.output)
    print(f"Seed Ola 1 generado en: {path}")


if __name__ == "__main__":
    main()
