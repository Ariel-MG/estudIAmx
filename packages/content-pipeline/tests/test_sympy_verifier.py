from __future__ import annotations

from estudiamx_content.models import OpcionReactivo, ReactivoDraft, SympyCheckSpec
from estudiamx_content.sympy_verifier import verificar_reactivo_sympy


def _draft_algebraico(
    *,
    respuesta_correcta: str = "A",
    opciones_expr: dict[str, str] | None = None,
    sympy_spec: SympyCheckSpec | None = None,
    tema_slug: str = "aritmetica-algebra-basica",
) -> ReactivoDraft:
    spec = sympy_spec
    if spec is None and opciones_expr is not None:
        spec = SympyCheckSpec(
            tipo="algebraico",
            expresion_fuente="(2*x - 3)**2",
            expresion_correcta="4*x**2 - 12*x + 9",
            opciones_expresiones=opciones_expr,
        )
    return ReactivoDraft(
        slug="test-alg-1",
        tema_slug=tema_slug,
        examen_slug="unam-area-4",
        concepto_clave="binomio-cuadrado",
        enunciado_md="Desarrolla la expresión algebraica $(2x - 3)^2$.",
        opciones=[
            OpcionReactivo(clave="A", texto_md="$4x^2 - 12x + 9$", explicacion_md="Aplica $(a-b)^2 = a^2 - 2ab + b^2$."),
            OpcionReactivo(clave="B", texto_md="$4x^2 - 9$", explicacion_md="Omite el doble producto central."),
            OpcionReactivo(clave="C", texto_md="$4x^2 + 12x + 9$", explicacion_md="Cambia el signo del término lineal."),
            OpcionReactivo(clave="D", texto_md="$4x^2 - 6x + 9$", explicacion_md="Olvida multiplicar por 2 el producto cruzado."),
        ],
        respuesta_correcta=respuesta_correcta,
        desarrollo_paso_a_paso_md="1. $(2x)^2 = 4x^2$. 2. $-2(2x)(3) = -12x$. 3. $(-3)^2 = 9$.",
        tiempo_objetivo_seg=45,
        sympy_spec=spec,
    )


def test_sympy_aprueba_expresion_algebraica_y_distractores_distintos() -> None:
    draft = _draft_algebraico(
        opciones_expr={
            "A": "4*x**2 - 12*x + 9",
            "B": "4*x**2 - 9",
            "C": "4*x**2 + 12*x + 9",
            "D": "4*x**2 - 6*x + 9",
        }
    )
    res = verificar_reactivo_sympy(draft)
    assert res.aplica is True
    assert res.aprobado is True
    assert res.errores == []


def test_sympy_rechaza_opcion_marcada_incorrecta() -> None:
    draft = _draft_algebraico(
        respuesta_correcta="B",
        opciones_expr={
            "A": "4*x**2 - 12*x + 9",
            "B": "4*x**2 - 9",
            "C": "4*x**2 + 12*x + 9",
            "D": "4*x**2 - 6*x + 9",
        },
    )
    res = verificar_reactivo_sympy(draft)
    assert res.aprobado is False
    assert any("no coincide con el resultado verificado" in e for e in res.errores)


def test_sympy_rechaza_distractores_matematicamente_equivalentes() -> None:
    draft = _draft_algebraico(
        opciones_expr={
            "A": "4*x**2 - 12*x + 9",
            "B": "(2*x - 3)*(2*x + 3)",
            "C": "4*x**2 - 9",  # equivalente a B
            "D": "4*x**2 - 6*x + 9",
        }
    )
    res = verificar_reactivo_sympy(draft)
    assert res.aprobado is False
    assert any("equivalentes" in e for e in res.errores)


def test_sympy_verifica_derivada_integral_y_ecuacion() -> None:
    derivada_draft = _draft_algebraico(
        tema_slug="calculo-diferencial-integral",
        sympy_spec=SympyCheckSpec(
            tipo="derivada",
            expresion_fuente="3*x**3 - 2*x**2 + 5",
            expresion_correcta="9*x**2 - 4*x",
            opciones_expresiones={
                "A": "9*x**2 - 4*x",
                "B": "9*x**2 - 4*x + 5",
                "C": "3*x**2 - 2*x",
                "D": "9*x**3 - 4*x**2",
            },
        ),
    )
    assert verificar_reactivo_sympy(derivada_draft).aprobado is True

    integral_draft = _draft_algebraico(
        tema_slug="calculo-diferencial-integral",
        sympy_spec=SympyCheckSpec(
            tipo="integral",
            expresion_fuente="3*x**2 + 2*x",
            limites_integracion=("0", "2"),
            expresion_correcta="12",
            opciones_expresiones={"A": "12", "B": "10", "C": "16", "D": "8"},
        ),
    )
    assert verificar_reactivo_sympy(integral_draft).aprobado is True

    ecuacion_draft = _draft_algebraico(
        tema_slug="ecuaciones-y-funciones",
        sympy_spec=SympyCheckSpec(
            tipo="ecuacion",
            expresion_fuente="3*x + 5 = 20",
            expresion_correcta="5",
            opciones_expresiones={"A": "5", "B": "8", "C": "15", "D": "-5"},
        ),
    )
    assert verificar_reactivo_sympy(ecuacion_draft).aprobado is True


def test_sympy_exige_spec_en_ciencias_exactas_y_omite_en_humanidades() -> None:
    exacta_sin_spec = _draft_algebraico(tema_slug="fisica" if False else "cinematica", sympy_spec=None)
    res_exacta = verificar_reactivo_sympy(exacta_sin_spec, exigir_en_ciencias_exactas=True)
    assert res_exacta.aplica is True
    assert res_exacta.aprobado is False
    assert res_exacta.motivo == "sympy_spec_faltante"

    humanidades_sin_spec = _draft_algebraico(tema_slug="logica-y-argumentacion", sympy_spec=None)
    res_hum = verificar_reactivo_sympy(humanidades_sin_spec, exigir_en_ciencias_exactas=True)
    assert res_hum.aplica is False
    assert res_hum.aprobado is True
    assert res_hum.motivo == "no_ciencia_exacta"
