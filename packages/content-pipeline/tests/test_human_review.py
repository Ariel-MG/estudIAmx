from __future__ import annotations

import json
from pathlib import Path

from estudiamx_content.human_review import (
    ManifiestoCuarentena,
    exportar_paquete_muestreo,
    promover_estado,
)
from estudiamx_content.models import Layer1Result, Layer2Result, Layer3Result
from estudiamx_content.wave1_humanidades import obtener_reactivos_humanidades_ola_1


def test_promover_estado_exige_tres_capas_y_respeta_cuarentena() -> None:
    reactivo = obtener_reactivos_humanidades_ola_1()[0]
    c1_ok = Layer1Result(aplica=False, aprobado=True, motivo="no_ciencia_exacta")
    c1_fail = Layer1Result(aplica=True, aprobado=False, errores=["fallo sympy"])
    c2_ok = Layer2Result(
        aprobado=True,
        modelo_generador="gemini-2.5-pro",
        familia_generador="gemini",
        modelo_auditor="claude-3-7-sonnet",
        familia_auditor="claude",
    )
    c2_fail = c2_ok.model_copy(update={"aprobado": False, "errores": ["fallo auditor"]})
    c3_ok = Layer3Result(aprobado=True, revisor="dev", en_cuarentena=False)
    c3_cuarentena = Layer3Result(aprobado=False, revisor="dev", en_cuarentena=True)

    # Sin Capa 3 aprobada -> permanece borrador
    assert promover_estado(reactivo, c1_ok, c2_ok, None) == "borrador"
    # Con las 3 capas aprobadas -> publicado
    assert promover_estado(reactivo, c1_ok, c2_ok, c3_ok) == "publicado"
    # Falla Capa 1 o Capa 2 -> cuarentena
    assert promover_estado(reactivo, c1_fail, c2_ok, c3_ok) == "cuarentena"
    assert promover_estado(reactivo, c1_ok, c2_fail, c3_ok) == "cuarentena"
    # Marcado en cuarentena por revisión o manifiesto -> cuarentena
    assert promover_estado(reactivo, c1_ok, c2_ok, c3_cuarentena) == "cuarentena"

    manifiesto = ManifiestoCuarentena()
    manifiesto.agregar(reactivo.slug, "Reportado en revisión de piloto")
    assert promover_estado(reactivo, c1_ok, c2_ok, c3_ok, manifiesto=manifiesto) == "cuarentena"


def test_exportar_paquete_muestreo_y_persistencia_cuarentena(tmp_path: Path) -> None:
    reactivos = obtener_reactivos_humanidades_ola_1()
    manifiesto = ManifiestoCuarentena()
    manifiesto.agregar(reactivos[0].slug, "Revisar redacción de distractor C", "mafer-piloto")

    rutas = exportar_paquete_muestreo(
        reactivos,
        tmp_path / "paquete",
        proporcion=0.25,
        min_por_tema=1,
        manifiesto=manifiesto,
    )

    assert rutas["json"].exists()
    assert rutas["markdown"].exists()
    assert rutas["cuarentena"].exists()

    data = json.loads(rutas["json"].read_text(encoding="utf-8"))
    assert data["total_banco"] == len(reactivos)
    assert data["total_muestra"] >= len({r.tema_slug for r in reactivos})

    reloaded = ManifiestoCuarentena.cargar_json(rutas["cuarentena"])
    assert reloaded.esta_en_cuarentena(reactivos[0].slug) is True
    assert len(reloaded.listar()) == 1
