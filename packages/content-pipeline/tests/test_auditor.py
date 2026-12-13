from __future__ import annotations

from estudiamx_content.auditor import DeterministicOfflineAuditor, detectar_familia_modelo
from estudiamx_content.models import OpcionReactivo, ReactivoDraft


def _base_draft(**overrides: object) -> ReactivoDraft:
    data: dict[str, object] = {
        "slug": "test-aud-1",
        "tema_slug": "logica-y-argumentacion",
        "examen_slug": "unam-area-4",
        "concepto_clave": "falacias",
        "enunciado_md": "Identifica qué falacia informal se comete al atacar a la persona en vez del argumento.",
        "opciones": [
            OpcionReactivo(clave="A", texto_md="Ad hominem", explicacion_md="Descalifica al emisor en lugar de refutar sus premisas."),
            OpcionReactivo(clave="B", texto_md="Ad populum", explicacion_md="Apela a la mayoría popular como si probara verdad."),
            OpcionReactivo(clave="C", texto_md="Falso dilema", explicacion_md="Reduce varias salidas posibles a solo dos extremos."),
            OpcionReactivo(clave="D", texto_md="Ad baculum", explicacion_md="Recurre a amenaza o coerción para imponer una tesis."),
        ],
        "respuesta_correcta": "A",
        "desarrollo_paso_a_paso_md": "1. Evalúa si se ataca la tesis o a quien la enuncia. 2. Atacar a la persona es ad hominem.",
        "tiempo_objetivo_seg": 45,
        "modelo_generador": "gemini-2.5-pro",
    }
    data.update(overrides)
    return ReactivoDraft(**data)


def test_detectar_familia_modelo() -> None:
    assert detectar_familia_modelo("gemini-2.5-pro") == "gemini"
    assert detectar_familia_modelo("claude-3-7-sonnet") == "claude"
    assert detectar_familia_modelo("gpt-4.1") == "openai"
    assert detectar_familia_modelo("qwen2.5-14b-instruct") == "qwen"


def test_auditor_exige_familia_de_modelo_independiente() -> None:
    auditor_misma_familia = DeterministicOfflineAuditor(modelo_auditor="gemini-2.0-flash-auditor")
    res = auditor_misma_familia.auditar(_base_draft(modelo_generador="gemini-2.5-pro"))
    assert res.aprobado is False
    assert any("misma familia" in e for e in res.errores)

    auditor_independiente = DeterministicOfflineAuditor(modelo_auditor="claude-3-7-sonnet-auditor")
    res_ok = auditor_independiente.auditar(_base_draft(modelo_generador="gemini-2.5-pro"))
    assert res_ok.aprobado is True
    assert res_ok.familia_generador == "gemini"
    assert res_ok.familia_auditor == "claude"


def test_auditor_rechaza_tono_adulador_y_emojis() -> None:
    auditor = DeterministicOfflineAuditor()
    draft = _base_draft(
        desarrollo_paso_a_paso_md="¡Excelente! 🎉 Aquí tienes la solución paso a paso muy sencilla."
    )
    res = auditor.auditar(draft)
    assert res.aprobado is False
    assert any("adulador" in e for e in res.errores)
    assert any("Emoji" in e for e in res.errores)


def test_auditor_valida_incisos_4_vs_5_y_explicaciones_especificas() -> None:
    auditor = DeterministicOfflineAuditor()
    # UAM exige 5 incisos (A..E); con 4 debe fallar
    draft_uam_mal = _base_draft(examen_slug="uam-cad")
    res_uam = auditor.auditar(draft_uam_mal)
    assert res_uam.aprobado is False
    assert any("exige incisos ['A', 'B', 'C', 'D', 'E']" in e for e in res_uam.errores)

    # Explicaciones repetidas deben fallar
    draft_exp_rep = _base_draft(
        opciones=[
            OpcionReactivo(clave="A", texto_md="Opción 1", explicacion_md="Explicación repetida exactamente igual."),
            OpcionReactivo(clave="B", texto_md="Opción 2", explicacion_md="Explicación repetida exactamente igual."),
            OpcionReactivo(clave="C", texto_md="Opción 3", explicacion_md="Explicación distinta para el inciso C."),
            OpcionReactivo(clave="D", texto_md="Opción 4", explicacion_md="Explicación distinta para el inciso D."),
        ]
    )
    res_rep = auditor.auditar(draft_exp_rep)
    assert res_rep.aprobado is False
    assert any("repite otra explicación" in e for e in res_rep.errores)


def test_auditor_rechaza_svg_inseguro_con_script() -> None:
    auditor = DeterministicOfflineAuditor()
    draft = _base_draft(
        estimulo_tipo="svg",
        estimulo_contenido='<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
    )
    res = auditor.auditar(draft)
    assert res.aprobado is False
    assert any("scripts" in e for e in res.errores)
