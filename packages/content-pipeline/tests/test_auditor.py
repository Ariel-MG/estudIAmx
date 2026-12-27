from __future__ import annotations

from estudiamx_content.auditor import (
    REFERENCIA_ESTIMULO_VISUAL_PATTERN,
    DeterministicOfflineAuditor,
    detectar_familia_modelo,
    es_svg_valido,
    es_url_imagen_segura,
)
from estudiamx_content.generator import obtener_reactivos_ola_1
from estudiamx_content.models import OpcionReactivo, ReactivoDraft
from estudiamx_content.simulacros_generator import obtener_reactivos_simulacros_ola_1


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


def test_auditor_valida_formato_svg_e_imagen_curada() -> None:
    auditor = DeterministicOfflineAuditor()

    # SVG válido con <title> o aria-label pasa en svg e imagen_curada
    svg_ok = '<svg xmlns="http://www.w3.org/2000/svg" aria-label="Esquema"><rect width="10" height="10"/></svg>'
    assert auditor.auditar(_base_draft(estimulo_tipo="svg", estimulo_contenido=svg_ok)).aprobado is True
    assert auditor.auditar(_base_draft(estimulo_tipo="imagen_curada", estimulo_contenido=svg_ok)).aprobado is True

    # URLs seguras pasan en imagen_curada pero no en svg
    for url in ("/images/lamina.png", "https://cdn.estudiamx.mx/lamina.webp", "http://localhost/lamina.jpg"):
        assert auditor.auditar(_base_draft(estimulo_tipo="imagen_curada", estimulo_contenido=url)).aprobado is True
        res_svg = auditor.auditar(_base_draft(estimulo_tipo="svg", estimulo_contenido=url))
        assert res_svg.aprobado is False

    # SVG sin <title> ni aria-label falla
    svg_sin_acc = '<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/></svg>'
    assert auditor.auditar(_base_draft(estimulo_tipo="svg", estimulo_contenido=svg_sin_acc)).aprobado is False
    assert auditor.auditar(_base_draft(estimulo_tipo="imagen_curada", estimulo_contenido=svg_sin_acc)).aprobado is False

    # Contenido arbitrario o URL insegura falla en imagen_curada
    for malo in ("lamina-talud.png", "//evil.example/x.png", "javascript:alert(1)", "   "):
        res = auditor.auditar(_base_draft(estimulo_tipo="imagen_curada", estimulo_contenido=malo))
        assert res.aprobado is False


def test_auditor_rechaza_enunciado_que_pide_lamina_con_estimulo_ninguno() -> None:
    auditor = DeterministicOfflineAuditor()

    enunciados_invalidos = (
        "Observa el perfil arquitectónico de la lámina y selecciona el sistema constructivo correcto.",
        "Con base en la siguiente imagen, identifica la estructura celular señalada.",
        "Analiza el diagrama de fuerzas y determina la aceleración neta del bloque.",
        "Según la figura mostrada, ¿cuál es el valor del ángulo marcado?",
        "Revisa el esquema de perspectiva lineal e indica qué representa la línea punteada.",
    )
    for enunciado in enunciados_invalidos:
        res = auditor.auditar(_base_draft(estimulo_tipo="ninguno", estimulo_contenido=None, enunciado_md=enunciado))
        assert res.aprobado is False, f"Debió rechazar enunciado sin estímulo: {enunciado}"
        assert any("estimulo_tipo es 'ninguno'" in e for e in res.errores)

    # Usos literarios/no visuales de 'figura' siguen permitidos con estimulo_tipo='ninguno'
    enunciado_literario = "¿Qué figura retórica aparece en el verso: 'Sus ojos eran dos luceros en la noche'?"
    res_lit = auditor.auditar(
        _base_draft(estimulo_tipo="ninguno", estimulo_contenido=None, enunciado_md=enunciado_literario)
    )
    assert res_lit.aprobado is True


def test_ola1_estimulos_visuales_son_svg_valido_o_url_segura() -> None:
    corpus = [*obtener_reactivos_ola_1(), *obtener_reactivos_simulacros_ola_1()]
    visuales = [r for r in corpus if r.estimulo_tipo in ("svg", "imagen_curada")]
    imagenes_curadas = [r for r in visuales if r.estimulo_tipo == "imagen_curada"]

    assert len(visuales) > 0
    assert len(imagenes_curadas) >= 8

    for r in visuales:
        assert r.estimulo_contenido and r.estimulo_contenido.strip(), (
            f"{r.slug} ({r.estimulo_tipo}) tiene estimulo_contenido vacío"
        )
        contenido = r.estimulo_contenido.strip()
        if r.estimulo_tipo == "svg":
            assert es_svg_valido(contenido), (
                f"{r.slug} tiene estimulo_tipo='svg' pero no es un <svg> válido con <title> o aria-label"
            )
        else:
            assert es_svg_valido(contenido) or es_url_imagen_segura(contenido), (
                f"{r.slug} tiene estimulo_tipo='imagen_curada' pero su contenido no es un <svg> válido ni URL segura"
            )


def test_ola1_reactivos_sin_estimulo_no_piden_observar_lamina() -> None:
    auditor = DeterministicOfflineAuditor()
    corpus = [*obtener_reactivos_ola_1(), *obtener_reactivos_simulacros_ola_1()]
    sin_estimulo = [r for r in corpus if r.estimulo_tipo == "ninguno"]

    assert len(sin_estimulo) > 0
    for r in sin_estimulo:
        assert not REFERENCIA_ESTIMULO_VISUAL_PATTERN.search(r.enunciado_md), (
            f"{r.slug} tiene estimulo_tipo='ninguno' pero su enunciado pide observar un estímulo visual: {r.enunciado_md}"
        )
        res = auditor.auditar(r)
        assert res.aprobado is True, f"{r.slug} falló auditoría de Capa 2: {res.errores}"
