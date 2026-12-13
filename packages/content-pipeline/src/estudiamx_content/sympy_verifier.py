"""Capa 1: Verificador programático simbólico y numérico con SymPy."""

from __future__ import annotations

import sympy as sp

from estudiamx_content.catalog import TEMAS_CANONICOS
from estudiamx_content.models import Layer1Result, ReactivoDraft, SympyCheckSpec


def _parse_expr(raw: str) -> sp.Expr:
    try:
        expr = sp.sympify(raw)
    except (sp.SympifyError, SyntaxError, TypeError, ValueError) as exc:
        raise ValueError(f"Expresión SymPy inválida '{raw}': {exc}") from exc
    if not isinstance(expr, sp.Basic):
        raise TypeError(f"La expresión '{raw}' no produce un objeto simbólico válido.")
    return sp.simplify(expr)


def _son_equivalentes(a: sp.Expr, b: sp.Expr, tolerancia: float = 1e-9) -> bool:
    if a == b:
        return True
    try:
        diff = sp.simplify(a - b)
        if diff == 0:
            return True
        if diff.is_number:
            return abs(complex(diff.evalf())) <= tolerancia
        eq = a.equals(b)
        if eq is True:
            return True
    except (TypeError, ValueError):
        return False
    return False


def _calcular_esperado(spec: SympyCheckSpec) -> sp.Expr:
    var = sp.Symbol(spec.variable)

    if spec.tipo == "derivada":
        if not spec.expresion_fuente:
            raise ValueError("SympyCheckSpec de tipo 'derivada' requiere expresion_fuente.")
        fuente = _parse_expr(spec.expresion_fuente)
        calculado = sp.simplify(sp.diff(fuente, var))
        esperado = _parse_expr(spec.expresion_correcta)
        if not _son_equivalentes(calculado, esperado, spec.tolerancia):
            raise ValueError(
                f"Derivada calculada ({calculado}) no coincide con expresion_correcta ({esperado})."
            )
        return calculado

    if spec.tipo == "integral":
        if not spec.expresion_fuente:
            raise ValueError("SympyCheckSpec de tipo 'integral' requiere expresion_fuente.")
        fuente = _parse_expr(spec.expresion_fuente)
        if spec.limites_integracion is not None:
            lim_inf = _parse_expr(spec.limites_integracion[0])
            lim_sup = _parse_expr(spec.limites_integracion[1])
            calculado = sp.simplify(sp.integrate(fuente, (var, lim_inf, lim_sup)))
        else:
            calculado = sp.simplify(sp.integrate(fuente, var))
        esperado = _parse_expr(spec.expresion_correcta)
        if not _son_equivalentes(calculado, esperado, spec.tolerancia):
            raise ValueError(
                f"Integral calculada ({calculado}) no coincide con expresion_correcta ({esperado})."
            )
        return calculado

    if spec.tipo == "ecuacion":
        if not spec.expresion_fuente:
            raise ValueError("SympyCheckSpec de tipo 'ecuacion' requiere expresion_fuente.")
        if "=" in spec.expresion_fuente:
            lhs_raw, rhs_raw = spec.expresion_fuente.split("=", maxsplit=1)
            ecuacion = sp.Eq(_parse_expr(lhs_raw), _parse_expr(rhs_raw))
        else:
            ecuacion = sp.Eq(_parse_expr(spec.expresion_fuente), 0)
        soluciones = [sp.simplify(s) for s in sp.solve(ecuacion, var)]
        esperado = _parse_expr(spec.expresion_correcta)
        if not any(_son_equivalentes(sol, esperado, spec.tolerancia) for sol in soluciones):
            raise ValueError(
                f"La solución esperada ({esperado}) no pertenece al conjunto solución ({soluciones})."
            )
        return esperado

    # algebraico, numerico, fisica, quimica
    esperado = _parse_expr(spec.expresion_correcta)
    if spec.expresion_fuente:
        calculado = _parse_expr(spec.expresion_fuente)
        if not _son_equivalentes(calculado, esperado, spec.tolerancia):
            raise ValueError(
                f"La expresión fuente ({calculado}) no equivale a expresion_correcta ({esperado})."
            )
        return calculado
    return esperado


def verificar_reactivo_sympy(
    reactivo: ReactivoDraft,
    *,
    exigir_en_ciencias_exactas: bool = True,
) -> Layer1Result:
    """Ejecuta la Capa 1 (SymPy) sobre un ReactivoDraft."""
    tema = TEMAS_CANONICOS.get(reactivo.tema_slug)
    es_exacta = tema.es_ciencia_exacta if tema is not None else False

    if reactivo.sympy_spec is None:
        if es_exacta and exigir_en_ciencias_exactas:
            return Layer1Result(
                aplica=True,
                aprobado=False,
                errores=[
                    f"El tema '{reactivo.tema_slug}' es de ciencias exactas y requiere sympy_spec."
                ],
                motivo="sympy_spec_faltante",
            )
        return Layer1Result(
            aplica=False,
            aprobado=True,
            motivo="no_ciencia_exacta",
        )

    spec = reactivo.sympy_spec
    errores: list[str] = []

    claves_reactivo = {opt.clave for opt in reactivo.opciones}
    claves_spec = set(spec.opciones_expresiones.keys())
    if claves_reactivo != claves_spec:
        errores.append(
            f"Las claves en sympy_spec ({sorted(claves_spec)}) no coinciden con las opciones ({sorted(claves_reactivo)})."
        )

    try:
        esperado = _calcular_esperado(spec)
    except (TypeError, ValueError) as exc:
        return Layer1Result(
            aplica=True,
            aprobado=False,
            errores=[*errores, str(exc)],
            motivo="error_calculo_sympy",
        )

    parsed_options: dict[str, sp.Expr] = {}
    for clave, raw_expr in spec.opciones_expresiones.items():
        try:
            parsed_options[clave] = _parse_expr(raw_expr)
        except (TypeError, ValueError) as exc:
            errores.append(f"Opción {clave}: {exc}")

    if errores:
        return Layer1Result(
            aplica=True,
            aprobado=False,
            valor_calculado=str(esperado),
            errores=errores,
            motivo="error_parseo_opciones",
        )

    # 1) Validar que la opción marcada coincide con el valor esperado
    opcion_correcta_expr = parsed_options[reactivo.respuesta_correcta]
    if not _son_equivalentes(opcion_correcta_expr, esperado, spec.tolerancia):
        errores.append(
            f"La opción marcada '{reactivo.respuesta_correcta}' ({opcion_correcta_expr}) "
            f"no coincide con el resultado verificado ({esperado})."
        )

    # 2) Validar que todos los distractores son distintos de la correcta y distintos entre sí
    claves_ordenadas = sorted(parsed_options.keys())
    for i, clave_a in enumerate(claves_ordenadas):
        expr_a = parsed_options[clave_a]
        if clave_a != reactivo.respuesta_correcta and _son_equivalentes(
            expr_a, esperado, spec.tolerancia
        ):
            errores.append(
                f"El distractor '{clave_a}' ({expr_a}) es matemáticamente equivalente a la respuesta correcta ({esperado})."
            )
        for clave_b in claves_ordenadas[i + 1 :]:
            expr_b = parsed_options[clave_b]
            if _son_equivalentes(expr_a, expr_b, spec.tolerancia):
                errores.append(
                    f"Las opciones '{clave_a}' y '{clave_b}' son matemáticamente equivalentes ({expr_a})."
                )

    return Layer1Result(
        aplica=True,
        aprobado=len(errores) == 0,
        valor_calculado=str(esperado),
        errores=errores,
        motivo="ok" if not errores else "fallo_verificacion_sympy",
    )
