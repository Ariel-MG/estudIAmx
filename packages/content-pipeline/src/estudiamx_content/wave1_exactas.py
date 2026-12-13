"""Reactivos verificados (Ola 1) para los 12 Temas de ciencias exactas y escalas."""

from __future__ import annotations

from estudiamx_content.models import ClaveOpcion, OpcionReactivo, ReactivoDraft, SympyCheckSpec
from estudiamx_content.svg_assets import (
    svg_diagrama_fuerzas,
    svg_recta_cartesiana,
    svg_triangulo_rectangulo,
)

CLAVES_4: tuple[ClaveOpcion, ...] = ("A", "B", "C", "D")
CLAVES_5: tuple[ClaveOpcion, ...] = ("A", "B", "C", "D", "E")


def _armar_opciones(
    examen_slug: str,
    correcta_pos: int,
    correcta: tuple[str, str, str],
    distractores: list[tuple[str, str, str]],
) -> tuple[list[OpcionReactivo], ClaveOpcion, dict[ClaveOpcion, str]]:
    """Construye incisos (4 para UNAM/IPN/INBAL, 5 para UAM) y mapa de expresiones SymPy.

    Cada tupla es (texto_md, explicacion_md, expr_sympy).
    """
    claves = CLAVES_5 if examen_slug == "uam-cad" else CLAVES_4
    num_dist = len(claves) - 1
    elegidos = distractores[:num_dist]
    pos = correcta_pos % len(claves)
    ordenados = elegidos[:pos] + [correcta] + elegidos[pos:]

    opciones: list[OpcionReactivo] = []
    sympy_map: dict[ClaveOpcion, str] = {}
    for clave, (texto_md, explicacion_md, expr_sympy) in zip(claves, ordenados, strict=True):
        opciones.append(
            OpcionReactivo(clave=clave, texto_md=texto_md, explicacion_md=explicacion_md)
        )
        sympy_map[clave] = expr_sympy

    return opciones, claves[pos], sympy_map


def _generar_aritmetica_algebra() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Grupo 1: Leyes de exponentes (base + 3 variaciones = 4 reactivos)
    casos_exp = [
        ("alg-exp-base", "unam-area-4", False, 2, 3, 4, 2, 0),
        ("alg-exp-var1", "ipn-area-1", True, 3, 2, 5, 3, 1),
        ("alg-exp-var2", "uam-cad", True, 2, 5, 3, 4, 2),
        ("alg-exp-var3", "inbal-esmeralda-av", True, 5, 4, 2, 3, 3),
    ]
    for slug, examen, es_var, base, m, n, k, pos in casos_exp:
        exp_res = m + n - k
        val = base**exp_res
        correcta = (
            f"${val}$",
            f"Al multiplicar se suman exponentes (${m}+{n}={m + n}$) y al dividir se resta ${k}$, quedando ${base}^{exp_res}={val}$.",
            str(val),
        )
        distractores = [
            (
                f"${base ** (m + n + k)}$",
                f"Error de regla en el denominador: se sumó ${k}$ en vez de restarlo al dividir potencias de igual base.",
                str(base ** (m + n + k)),
            ),
            (
                f"${base ** (m * n - k)}$",
                f"Error al multiplicar exponentes en el numerador (${m}\\cdot{n}$) cuando la regla de producto exige sumarlos.",
                str(base ** (m * n - k)),
            ),
            (
                f"${base * exp_res}$",
                f"Confusión entre potenciación y multiplicación simple: se calculó ${base}\\times{exp_res}$ en lugar de ${base}^{exp_res}$.",
                str(base * exp_res),
            ),
            (
                f"${base ** (exp_res + 1)}$",
                f"Error de conteo en el exponente final: se obtuvo ${exp_res + 1}$ en lugar de ${exp_res}$.",
                str(base ** (exp_res + 1)),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="aritmetica-algebra-basica",
                examen_slug=examen,
                concepto_clave="leyes-exponentes-cociente",
                es_variacion=es_var,
                enunciado_md=f"Simplifica y evalúa la expresión $\\frac{{{base}^{m} \\cdot {base}^{n}}}{{{base}^{k}}}$.",
                estimulo_tipo="latex",
                estimulo_contenido=rf"\frac{{{base}^{m} \cdot {base}^{n}}}{{{base}^{k}}}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Suma los exponentes del numerador: ${base}^{{{m}+{n}}} = {base}^{{{m + n}}}$. "
                    f"2. Resta el exponente del denominador: ${base}^{{{m + n}-{k}}} = {base}^{{{exp_res}}}$. "
                    f"3. Evalúa la potencia: ${base}^{{{exp_res}}} = {val}$."
                ),
                tiempo_objetivo_seg=45,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"({base}**{m} * {base}**{n}) / ({base}**{k})",
                    expresion_correcta=str(val),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Grupo 2: Binomio al cuadrado (base + 2 variaciones = 3 reactivos)
    casos_bin = [
        ("alg-bin-base", "unam-area-4", False, 2, 3, 1),
        ("alg-bin-var1", "ipn-area-1", True, 3, 4, 2),
        ("alg-bin-var2", "uam-cad", True, 4, 5, 4),
    ]
    for slug, examen, es_var, a, b, pos in casos_bin:
        a2, ab2, b2 = a * a, 2 * a * b, b * b
        correcta = (
            f"${a2}x^2 - {ab2}x + {b2}$",
            f"Aplica $(u-v)^2 = u^2 - 2uv + v^2$: $({a}x)^2 = {a2}x^2$, $-2({a}x)({b}) = -{ab2}x$ y $(- {b})^2 = +{b2}$.",
            f"{a2}*x**2 - {ab2}*x + {b2}",
        )
        distractores = [
            (
                f"${a2}x^2 - {b2}$",
                "Omite el doble producto $-2ab$ y deja signo negativo en el término independiente como si fuera diferencia de cuadrados.",
                f"{a2}*x**2 - {b2}",
            ),
            (
                f"${a2}x^2 + {ab2}x + {b2}$",
                "Usa signo positivo en el término lineal cuando el binomio original tiene resta.",
                f"{a2}*x**2 + {ab2}*x + {b2}",
            ),
            (
                f"${a2}x^2 - {a * b}x + {b2}$",
                "Olvida multiplicar por $2$ el producto cruzado $ab$ en el término lineal.",
                f"{a2}*x**2 - {a * b}*x + {b2}",
            ),
            (
                f"${a}x^2 - {ab2}x + {b2}$",
                f"No eleva al cuadrado el coeficiente ${a}$ del término cuadrático.",
                f"{a}*x**2 - {ab2}*x + {b2}",
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="aritmetica-algebra-basica",
                examen_slug=examen,
                concepto_clave="desarrollo-binomio-cuadrado",
                es_variacion=es_var,
                enunciado_md=f"Desarrolla el producto notable $({a}x - {b})^2$.",
                estimulo_tipo="latex",
                estimulo_contenido=rf"({a}x - {b})^2",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Eleva el primer término al cuadrado: $({a}x)^2 = {a2}x^2$. "
                    f"2. Calcula el doble producto con su signo: $-2({a}x)({b}) = -{ab2}x$. "
                    f"3. Eleva el segundo término al cuadrado: $(-{b})^2 = {b2}$."
                ),
                tiempo_objetivo_seg=50,
                sympy_spec=SympyCheckSpec(
                    tipo="algebraico",
                    expresion_fuente=f"({a}*x - {b})**2",
                    expresion_correcta=f"{a2}*x**2 - {ab2}*x + {b2}",
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def _generar_ecuaciones_funciones() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Grupo 1: Ecuaciones lineales (base + 3 variaciones)
    casos_lin = [
        ("ec-lin-base", "unam-area-4", False, 3, 5, 20, 0),
        ("ec-lin-var1", "ipn-area-1", True, 4, 7, 31, 1),
        ("ec-lin-var2", "uam-cad", True, 5, 3, 38, 3),
        ("ec-lin-var3", "inbal-esmeralda-av", True, 2, 9, 25, 2),
    ]
    for slug, examen, es_var, a, b, c, pos in casos_lin:
        x_val = (c - b) // a
        correcta = (
            f"$x = {x_val}$",
            f"Resta ${b}$ en ambos lados para obtener ${a}x = {c - b}$ y divide entre ${a}$: $x = {x_val}$.",
            str(x_val),
        )
        distractores = [
            (
                f"$x = {(c + b) // a if (c + b) % a == 0 else x_val + 2}$",
                f"Error de signo al despejar: se sumó ${b}$ al lado derecho en lugar de restarlo.",
                str((c + b) // a if (c + b) % a == 0 else x_val + 2),
            ),
            (
                f"$x = {c - b}$",
                f"Se despejó ${a}x = {c - b}$ pero faltó dividir entre el coeficiente ${a}$.",
                str(c - b),
            ),
            (
                f"$x = {x_val - 1}$",
                "Error aritmético en la resta previa a la división final.",
                str(x_val - 1),
            ),
            (
                f"$x = {-x_val}$",
                "Se invirtió el signo de la incógnita al pasar el término independiente.",
                str(-x_val),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="ecuaciones-y-funciones",
                examen_slug=examen,
                concepto_clave="ecuacion-lineal-despeje",
                es_variacion=es_var,
                enunciado_md=f"Determina el valor de $x$ que satisface la ecuación ${a}x + {b} = {c}$.",
                estimulo_tipo="latex",
                estimulo_contenido=rf"{a}x + {b} = {c}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Resta ${b}$ en ambos lados: ${a}x = {c} - {b} = {c - b}$. "
                    f"2. Divide entre ${a}$: $x = \\frac{{{c - b}}}{{{a}}} = {x_val}$."
                ),
                tiempo_objetivo_seg=45,
                sympy_spec=SympyCheckSpec(
                    tipo="ecuacion",
                    expresion_fuente=f"{a}*x + {b} = {c}",
                    expresion_correcta=str(x_val),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Grupo 2: Evaluación de función cuadrática (base + 2 variaciones)
    casos_fun = [
        ("ec-fun-base", "unam-area-4", False, 2, -3, 1, 4, 2),
        ("ec-fun-var1", "ipn-area-1", True, 3, -2, 5, 3, 0),
        ("ec-fun-var2", "uam-cad", True, 2, 1, -4, 5, 1),
    ]
    for slug, examen, es_var, a, b, c, x0, pos in casos_fun:
        val = a * x0 * x0 + b * x0 + c
        signo_b = f"+ {b}x" if b >= 0 else f"- {abs(b)}x"
        signo_c = f"+ {c}" if c >= 0 else f"- {abs(c)}"
        correcta = (
            f"${val}$",
            f"Sustituye $x={x0}$: ${a}({x0}^2) {signo_b.replace('x', f'({x0})')} {signo_c} = {val}$.",
            str(val),
        )
        distractores = [
            (
                f"${a * x0 + b * x0 + c}$",
                "Olvidó elevar $x$ al cuadrado en el término cuadrático.",
                str(a * x0 + b * x0 + c),
            ),
            (
                f"${(a * x0) ** 2 + b * x0 + c}$",
                f"Elevó al cuadrado todo $({a}\\cdot{x0})^2$ en vez de aplicar el cuadrado solo a $x$.",
                str((a * x0) ** 2 + b * x0 + c),
            ),
            (
                f"${val - 2 * b * x0}$",
                "Invirtió el signo del término lineal al sustituir el valor de $x$.",
                str(val - 2 * b * x0),
            ),
            (
                f"${val - c}$",
                "Omitió sumar el término independiente al final de la evaluación.",
                str(val - c),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="ecuaciones-y-funciones",
                examen_slug=examen,
                concepto_clave="evaluacion-funcion-cuadratica",
                es_variacion=es_var,
                enunciado_md=f"Dada la función $f(x) = {a}x^2 {signo_b} {signo_c}$, calcula el valor de $f({x0})$.",
                estimulo_tipo="latex",
                estimulo_contenido=rf"f(x) = {a}x^2 {signo_b} {signo_c}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Eleva $x={x0}$ al cuadrado: ${x0}^2 = {x0 * x0}$. "
                    f"2. Multiplica por ${a}$: ${a * x0 * x0}$. "
                    f"3. Suma el término lineal (${b * x0}$) y el término independiente (${c}$): ${val}$."
                ),
                tiempo_objetivo_seg=55,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"{a}*({x0})**2 + ({b})*({x0}) + ({c})",
                    expresion_correcta=str(val),
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def _generar_geometria_trigonometria() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Grupo 1: Teorema de Pitágoras con SVG determinístico (base + 2 variaciones)
    ternas = [
        ("geo-pit-base", "unam-area-4", False, 3, 4, 5, 1),
        ("geo-pit-var1", "ipn-area-1", True, 6, 8, 10, 2),
        ("geo-pit-var2", "uam-cad", True, 5, 12, 13, 0),
    ]
    for slug, examen, es_var, a, b, c, pos in ternas:
        correcta = (
            f"${c}$",
            f"Por Pitágoras, $c = \\sqrt{{{a}^2 + {b}^2}} = \\sqrt{{{a * a + b * b}}} = {c}$.",
            str(c),
        )
        distractores = [
            (
                f"${a + b}$",
                "Sumó directamente los catetos sin elevar al cuadrado ni extraer raíz.",
                str(a + b),
            ),
            (
                f"${a * a + b * b}$",
                "Obtuvo $c^2$ correctamente pero olvidó aplicar la raíz cuadrada final.",
                str(a * a + b * b),
            ),
            (
                f"${c + 1}$",
                "Error de aproximación al calcular la raíz cuadrada de la suma de cuadrados.",
                str(c + 1),
            ),
            (
                f"${abs(b - a)}$",
                "Restó los catetos en lugar de aplicar la suma de sus cuadrados.",
                str(abs(b - a)),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="geometria-y-trigonometria",
                examen_slug=examen,
                concepto_clave="teorema-pitagoras-hipotenusa",
                es_variacion=es_var,
                enunciado_md=f"En el triángulo rectángulo de la figura los catetos miden ${a}$ y ${b}$. ¿Cuánto mide la hipotenusa $c$?",
                estimulo_tipo="svg",
                estimulo_contenido=svg_triangulo_rectangulo(a, b, "c = ?"),
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Aplica $c^2 = a^2 + b^2 = {a}^2 + {b}^2 = {a * a} + {b * b} = {a * a + b * b}$. "
                    f"2. Extrae la raíz cuadrada positiva: $c = \\sqrt{{{a * a + b * b}}} = {c}$."
                ),
                tiempo_objetivo_seg=50,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"sqrt({a}**2 + {b}**2)",
                    expresion_correcta=str(c),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Grupo 2: Razón trigonométrica tangente con SVG (base + 2 variaciones)
    casos_trig = [
        ("geo-tan-base", "unam-area-4", False, 3, 4, 5, 0),
        ("geo-tan-var1", "ipn-area-1", True, 5, 12, 13, 3),
        ("geo-tan-var2", "uam-cad", True, 8, 15, 17, 2),
    ]
    for slug, examen, es_var, op, ady, hip, pos in casos_trig:
        correcta = (
            f"$\\frac{{{op}}}{{{ady}}}$",
            f"La tangente de $\\theta$ es cateto opuesto entre cateto adyacente: $\\tan\\theta = \\frac{{{op}}}{{{ady}}}$.",
            f"Rational({op}, {ady})",
        )
        distractores = [
            (
                f"$\\frac{{{op}}}{{{hip}}}$",
                "Corresponde a $\\sin\\theta$ (opuesto entre hipotenusa), no a la tangente.",
                f"Rational({op}, {hip})",
            ),
            (
                f"$\\frac{{{ady}}}{{{hip}}}$",
                "Corresponde a $\\cos\\theta$ (adyacente entre hipotenusa), no a la tangente.",
                f"Rational({ady}, {hip})",
            ),
            (
                f"$\\frac{{{ady}}}{{{op}}}$",
                "Invierte la razón y corresponde a $\\cot\\theta$ (adyacente entre opuesto).",
                f"Rational({ady}, {op})",
            ),
            (
                f"$\\frac{{{hip}}}{{{ady}}}$",
                "Corresponde a $\\sec\\theta$ (hipotenusa entre adyacente), no a la tangente.",
                f"Rational({hip}, {ady})",
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="geometria-y-trigonometria",
                examen_slug=examen,
                concepto_clave="razones-trigonometricas-tangente",
                es_variacion=es_var,
                enunciado_md=f"Con base en el triángulo rectángulo mostrado (opuesto ${op}$, adyacente ${ady}$, hipotenusa ${hip}$), ¿cuál es el valor exacto de $\\tan\\theta$?",
                estimulo_tipo="svg",
                estimulo_contenido=svg_triangulo_rectangulo(op, ady, str(hip)),
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Identifica respecto a $\\theta$: cateto opuesto $= {op}$ y cateto adyacente $= {ady}$. "
                    f"2. Aplica $\\tan\\theta = \\frac{{\\text{{opuesto}}}}{{\\text{{adyacente}}}} = \\frac{{{op}}}{{{ady}}}$."
                ),
                tiempo_objetivo_seg=45,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"Rational({op}, {ady})",
                    expresion_correcta=f"Rational({op}, {ady})",
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def _generar_geometria_analitica() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Grupo 1: Pendiente entre dos puntos con gráfica SVG (base + 2 variaciones)
    casos_pend = [
        ("ana-pend-base", "unam-area-4", False, 1, 3, 3, 7, 2, 1, 1),
        ("ana-pend-var1", "ipn-area-1", True, -1, -2, 2, 7, 3, 1, 0),
        ("ana-pend-var2", "uam-cad", True, 0, 2, 4, -2, -1, 2, 4),
    ]
    for slug, examen, es_var, x1, y1, x2, y2, m, b, pos in casos_pend:
        correcta = (
            f"$m = {m}$",
            f"Aplica $m = \\frac{{{y2} - ({y1})}}{{{x2} - ({x1})}} = \\frac{{{y2 - y1}}}{{{x2 - x1}}} = {m}$.",
            str(m),
        )
        distractores = [
            (
                f"$m = {-m}$",
                "Invirtió el orden de resta solo en el numerador o solo en el denominador, cambiando el signo.",
                str(-m),
            ),
            (
                f"$m = {m + 1}$",
                "Error aritmético al restar las coordenadas verticales.",
                str(m + 1),
            ),
            (
                f"$m = {m + 3}$",
                "Confundió el cambio vertical $\\Delta y$ con la pendiente sin dividir entre $\\Delta x$.",
                str(m + 3),
            ),
            (
                f"$m = {m - 2}$",
                "Restó mal las abscisas al calcular el denominador de la pendiente.",
                str(m - 2),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="geometria-analitica",
                examen_slug=examen,
                concepto_clave="pendiente-recta-dos-puntos",
                es_variacion=es_var,
                enunciado_md=f"Calcula la pendiente $m$ de la recta que pasa por los puntos $A({x1}, {y1})$ y $B({x2}, {y2})$.",
                estimulo_tipo="svg",
                estimulo_contenido=svg_recta_cartesiana(m, b),
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Sustituye en $m = \\frac{{y_2 - y_1}}{{x_2 - x_1}} = \\frac{{{y2} - ({y1})}}{{{x2} - ({x1})}}$. "
                    f"2. Simplifica la fracción: $\\frac{{{y2 - y1}}}{{{x2 - x1}}} = {m}$."
                ),
                tiempo_objetivo_seg=50,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"({y2} - ({y1})) / ({x2} - ({x1}))",
                    expresion_correcta=str(m),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Grupo 2: Radio de la circunferencia en forma ordinaria (base + 2 variaciones)
    casos_circ = [
        ("ana-circ-base", "unam-area-4", False, 2, -3, 5, 2),
        ("ana-circ-var1", "ipn-area-1", True, -4, 1, 6, 3),
        ("ana-circ-var2", "uam-cad", True, 3, 2, 7, 1),
    ]
    for slug, examen, es_var, h, k, r, pos in casos_circ:
        r2 = r * r
        px = f"(x - {h})^2" if h >= 0 else f"(x + {abs(h)})^2"
        py = f"(y - {k})^2" if k >= 0 else f"(y + {abs(k)})^2"
        correcta = (
            f"$r = {r}$",
            f"En $(x-h)^2+(y-k)^2=r^2$ se tiene $r^2={r2}$, por lo que $r=\\sqrt{{{r2}}}={r}$.",
            str(r),
        )
        distractores = [
            (
                f"$r = {r2}$",
                f"Tomó $r^2={r2}$ directamente como radio sin extraer la raíz cuadrada.",
                str(r2),
            ),
            (
                f"$r = {2 * r}$",
                "Calculó el diámetro ($2r$) en lugar del radio.",
                str(2 * r),
            ),
            (
                f"$r = {r - 1}$",
                "Error al calcular la raíz cuadrada exacta del término constante.",
                str(r - 1),
            ),
            (
                f"$r = {r + 2}$",
                "Sumó coordenadas del centro al radio al leer la forma ordinaria.",
                str(r + 2),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="geometria-analitica",
                examen_slug=examen,
                concepto_clave="circunferencia-radio-forma-ordinaria",
                es_variacion=es_var,
                enunciado_md=f"¿Cuál es el radio de la circunferencia dada por ${px} + {py} = {r2}$?",
                estimulo_tipo="latex",
                estimulo_contenido=rf"{px} + {py} = {r2}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Compara con $(x-h)^2 + (y-k)^2 = r^2$ para identificar $r^2 = {r2}$. "
                    f"2. Extrae la raíz positiva: $r = \\sqrt{{{r2}}} = {r}$."
                ),
                tiempo_objetivo_seg=40,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"sqrt({r2})",
                    expresion_correcta=str(r),
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def _generar_calculo() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Grupo 1: Derivada polinomial (base + 2 variaciones)
    casos_der = [
        ("cal-der-base", "ipn-area-1", False, 3, 2, 5, 0),
        ("cal-der-var1", "unam-area-4", True, 4, 3, 7, 2),
        ("cal-der-var2", "uam-cad", True, 5, 4, 2, 3),
    ]
    for slug, examen, es_var, a, b, c, pos in casos_der:
        da, db = 3 * a, 2 * b
        correcta = (
            f"$f'(x) = {da}x^2 - {db}x$",
            f"Deriva término a término: $({a}x^3)'={da}x^2$, $(-{b}x^2)'=-{db}x$ y la derivada de ${c}$ es $0$.",
            f"{da}*x**2 - {db}*x",
        )
        distractores = [
            (
                f"$f'(x) = {da}x^2 - {db}x + {c}$",
                f"Olvidó que la derivada de la constante ${c}$ es cero.",
                f"{da}*x**2 - {db}*x + {c}",
            ),
            (
                f"$f'(x) = {a}x^2 - {b}x$",
                "Restó 1 a los exponentes pero olvidó multiplicar por el exponente original.",
                f"{a}*x**2 - {b}*x",
            ),
            (
                f"$f'(x) = {da}x^3 - {db}x^2$",
                "Multiplicó por el exponente pero no disminuyó en 1 el grado de cada potencia.",
                f"{da}*x**3 - {db}*x**2",
            ),
            (
                f"$f'(x) = {da}x^2 + {db}x$",
                "Cambió el signo del segundo término al derivar.",
                f"{da}*x**2 + {db}*x",
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="calculo-diferencial-integral",
                examen_slug=examen,
                concepto_clave="derivada-polinomial-regla-potencia",
                es_variacion=es_var,
                enunciado_md=f"Obtén la derivada $f'(x)$ de la función $f(x) = {a}x^3 - {b}x^2 + {c}$.",
                estimulo_tipo="latex",
                estimulo_contenido=rf"f(x) = {a}x^3 - {b}x^2 + {c}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Aplica $\\frac{{d}}{{dx}}(x^n) = nx^{{n-1}}$ a cada término: "
                    f"$3({a})x^2 - 2({b})x + 0 = {da}x^2 - {db}x$."
                ),
                tiempo_objetivo_seg=50,
                sympy_spec=SympyCheckSpec(
                    tipo="derivada",
                    expresion_fuente=f"{a}*x**3 - {b}*x**2 + {c}",
                    expresion_correcta=f"{da}*x**2 - {db}*x",
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Grupo 2: Integral definida (base + 2 variaciones)
    casos_int = [
        ("cal-int-base", "ipn-area-1", False, 3, 2, 0, 2, 12, 1),
        ("cal-int-var1", "unam-area-4", True, 3, 4, 0, 3, 45, 3),
        ("cal-int-var2", "uam-cad", True, 6, 2, 0, 2, 20, 4),
    ]
    for slug, examen, es_var, a, b, lim_a, lim_b, esperado, pos in casos_int:
        a3 = a // 3
        b2 = b // 2
        correcta = (
            f"${esperado}$",
            f"La antiderivada es $F(x)={a3}x^3 + {b2}x^2$; al evaluar $F({lim_b})-F({lim_a})$ resulta ${esperado}$.",
            str(esperado),
        )
        distractores = [
            (
                f"${esperado + 6}$",
                "Error al evaluar la potencia cúbica en el límite superior.",
                str(esperado + 6),
            ),
            (
                f"${a * lim_b**2 + b * lim_b}$",
                "Evaluó directamente el integrando en el límite superior sin integrar primero.",
                str(a * lim_b**2 + b * lim_b),
            ),
            (
                f"${esperado - 2}$",
                "Omitió parte del término cuadrático al aplicar el teorema fundamental del cálculo.",
                str(esperado - 2),
            ),
            (
                f"${-esperado}$",
                "Invirtió el orden de evaluación calculando $F(a)-F(b)$ en vez de $F(b)-F(a)$.",
                str(-esperado),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="calculo-diferencial-integral",
                examen_slug=examen,
                concepto_clave="integral-definida-polinomio",
                es_variacion=es_var,
                enunciado_md=f"Calcula el valor exacto de la integral definida $\\int_{{{lim_a}}}^{{{lim_b}}} ({a}x^2 + {b}x)\\,dx$.",
                estimulo_tipo="latex",
                estimulo_contenido=rf"\int_{{{lim_a}}}^{{{lim_b}}} ({a}x^2 + {b}x)\,dx",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Integra término a término: $F(x) = {a3}x^3 + {b2}x^2$. "
                    f"2. Evalúa en los límites: $F({lim_b}) - F({lim_a}) = {esperado}$."
                ),
                tiempo_objetivo_seg=60,
                sympy_spec=SympyCheckSpec(
                    tipo="integral",
                    expresion_fuente=f"{a}*x**2 + {b}*x",
                    limites_integracion=(str(lim_a), str(lim_b)),
                    expresion_correcta=str(esperado),
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def _generar_fisica() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Cinemática — Grupo 1: Desplazamiento en MRUA (base + 2 variaciones)
    casos_mrua = [
        ("fis-cin-base", "unam-area-4", False, 4, 2, 5, 0),
        ("fis-cin-var1", "ipn-area-1", True, 5, 4, 3, 2),
        ("fis-cin-var2", "uam-cad", True, 2, 6, 4, 1),
    ]
    for slug, examen, es_var, v0, a, t, pos in casos_mrua:
        dx = v0 * t + (a * t * t) // 2
        correcta = (
            f"${dx}\\,\\text{{m}}$",
            f"Sustituye en $\\Delta x = v_0 t + \\frac{{1}}{{2}}at^2 = {v0}({t}) + \\frac{{1}}{{2}}({a})({t}^2) = {dx}\\,\\text{{m}}$.",
            str(dx),
        )
        distractores = [
            (
                f"${v0 * t + a * t * t}\\,\\text{{m}}$",
                "Olvidó el factor $\\frac{1}{2}$ en el término acelerado $\\frac{1}{2}at^2$.",
                str(v0 * t + a * t * t),
            ),
            (
                f"${v0 * t}\\,\\text{{m}}$",
                "Usó fórmula de MRU ($v_0 t$) ignorando la aceleración constante.",
                str(v0 * t),
            ),
            (
                f"${v0 + a * t}\\,\\text{{m}}$",
                "Calculó la velocidad final $v_f = v_0 + at$ en lugar del desplazamiento.",
                str(v0 + a * t),
            ),
            (
                f"${dx + a * t}\\,\\text{{m}}$",
                "Error aritmético al sumar los términos de velocidad inicial y aceleración.",
                str(dx + a * t),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="cinematica",
                examen_slug=examen,
                concepto_clave="mrua-desplazamiento",
                es_variacion=es_var,
                enunciado_md=(
                    f"Un móvil avanza en línea recta con velocidad inicial $v_0 = {v0}\\,\\text{{m/s}}$ y "
                    f"aceleración constante $a = {a}\\,\\text{{m/s}}^2$ durante $t = {t}\\,\\text{{s}}$. "
                    "¿Qué distancia recorre?"
                ),
                estimulo_tipo="latex",
                estimulo_contenido=r"\Delta x = v_0 t + \frac{1}{2} a t^2",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Calcula $v_0 t = {v0}\\times{t} = {v0 * t}\\,\\text{{m}}$. "
                    f"2. Calcula $\\frac{{1}}{{2}}at^2 = \\frac{{1}}{{2}}({a})({t * t}) = {(a * t * t) // 2}\\,\\text{{m}}$. "
                    f"3. Suma ambos aportes: $\\Delta x = {dx}\\,\\text{{m}}$."
                ),
                tiempo_objetivo_seg=55,
                sympy_spec=SympyCheckSpec(
                    tipo="fisica",
                    expresion_fuente=f"{v0}*{t} + Rational(1,2)*{a}*{t}**2",
                    expresion_correcta=str(dx),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Cinemática — Grupo 2: Velocidad final en caída libre (base + 2 variaciones)
    casos_caida = [
        ("fis-cai-base", "unam-area-4", False, 3, 1),
        ("fis-cai-var1", "ipn-area-1", True, 4, 3),
        ("fis-cai-var2", "uam-cad", True, 5, 2),
    ]
    for slug, examen, es_var, t, pos in casos_caida:
        vf = 10 * t
        correcta = (
            f"${vf}\\,\\text{{m/s}}$",
            f"Al partir del reposo ($v_0=0$), $v_f = gt = (10)({t}) = {vf}\\,\\text{{m/s}}$.",
            str(vf),
        )
        distractores = [
            (
                f"${5 * t * t}\\,\\text{{m/s}}$",
                "Calculó la altura recorrida $\\frac{1}{2}gt^2$ en vez de la rapidez final.",
                str(5 * t * t),
            ),
            (
                f"${vf // 2}\\,\\text{{m/s}}$",
                "Dividió entre 2 la velocidad final confundiendo con la velocidad promedio.",
                str(vf // 2),
            ),
            (
                f"${10 + t}\\,\\text{{m/s}}$",
                "Sumó la gravedad y el tiempo en lugar de multiplicarlos.",
                str(10 + t),
            ),
            (
                f"${vf + 10}\\,\\text{{m/s}}$",
                "Tomó un segundo adicional al evaluar $v_f = gt$.",
                str(vf + 10),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="cinematica",
                examen_slug=examen,
                concepto_clave="caida-libre-velocidad-final",
                es_variacion=es_var,
                enunciado_md=(
                    f"Una esfera se deja caer desde el reposo. Considerando $g = 10\\,\\text{{m/s}}^2$ y "
                    f"despreciando la resistencia del aire, ¿cuál es su rapidez al cabo de ${t}\\,\\text{{s}}$?"
                ),
                estimulo_tipo="ninguno",
                estimulo_contenido=None,
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Como parte del reposo, $v_0 = 0$. "
                    f"2. Aplica $v_f = v_0 + gt = 0 + 10({t}) = {vf}\\,\\text{{m/s}}$."
                ),
                tiempo_objetivo_seg=40,
                sympy_spec=SympyCheckSpec(
                    tipo="fisica",
                    expresion_fuente=f"10*{t}",
                    expresion_correcta=str(vf),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Dinámica — Grupo 1: Segunda ley de Newton con fricción + SVG (base + 2 variaciones)
    casos_din = [
        ("fis-din-base", "unam-area-4", False, 5, 28, 8, 2),
        ("fis-din-var1", "ipn-area-1", True, 4, 34, 10, 0),
        ("fis-din-var2", "uam-cad", True, 6, 42, 12, 4),
    ]
    for slug, examen, es_var, m, f_ap, fric, pos in casos_din:
        f_neta = f_ap - fric
        acel = f_neta // m
        correcta = (
            f"${acel}\\,\\text{{m/s}}^2$",
            f"La fuerza neta es ${f_ap}-{fric}={f_neta}\\,\\text{{N}}$; entonces $a = \\frac{{{f_neta}}}{{{m}}} = {acel}\\,\\text{{m/s}}^2$.",
            str(acel),
        )
        distractores = [
            (
                f"${(f_ap + fric) // m if (f_ap + fric) % m == 0 else acel + 3}\\,\\text{{m/s}}^2$",
                "Sumó la fricción a la fuerza aplicada en lugar de restarla.",
                str((f_ap + fric) // m if (f_ap + fric) % m == 0 else acel + 3),
            ),
            (
                f"${f_neta}\\,\\text{{m/s}}^2$",
                f"Calculó la fuerza neta (${f_neta}\\,\\text{{N}}$) pero olvidó dividir entre la masa ${m}\\,\\text{{kg}}$.",
                str(f_neta),
            ),
            (
                f"${acel + 2}\\,\\text{{m/s}}^2$",
                "Ignoró parcialmente la fricción opuesta al movimiento.",
                str(acel + 2),
            ),
            (
                f"${m * acel}\\,\\text{{m/s}}^2$" if m * acel != f_neta else f"${acel + 1}\\,\\text{{m/s}}^2$",
                "Aplicó una razón incorrecta entre fuerza neta y masa.",
                str(acel + 1),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="dinamica-leyes-newton",
                examen_slug=examen,
                concepto_clave="segunda-ley-newton-friccion",
                es_variacion=es_var,
                enunciado_md=(
                    f"Sobre el bloque de ${m}\\,\\text{{kg}}$ del diagrama actúa una fuerza horizontal de "
                    f"${f_ap}\\,\\text{{N}}$ y una fricción opuesta de ${fric}\\,\\text{{N}}$. "
                    "¿Cuál es la magnitud de su aceleración?"
                ),
                estimulo_tipo="svg",
                estimulo_contenido=svg_diagrama_fuerzas(m, f_ap, fric),
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Calcula la fuerza resultante: $F_{{\\text{{neta}}}} = {f_ap} - {fric} = {f_neta}\\,\\text{{N}}$. "
                    f"2. Aplica la segunda ley de Newton: $a = \\frac{{{f_neta}}}{{{m}}} = {acel}\\,\\text{{m/s}}^2$."
                ),
                tiempo_objetivo_seg=50,
                sympy_spec=SympyCheckSpec(
                    tipo="fisica",
                    expresion_fuente=f"({f_ap} - {fric}) / {m}",
                    expresion_correcta=str(acel),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Dinámica — Grupo 2: Fuerza neta requerida (base + 2 variaciones)
    casos_fza = [
        ("fis-fza-base", "ipn-area-1", False, 8, 3, 1),
        ("fis-fza-var1", "unam-area-4", True, 12, 4, 3),
        ("fis-fza-var2", "uam-cad", True, 15, 2, 0),
    ]
    for slug, examen, es_var, m, a, pos in casos_fza:
        f_val = m * a
        correcta = (
            f"${f_val}\\,\\text{{N}}$",
            f"Por la segunda ley de Newton, $F = m\\cdot a = {m}({a}) = {f_val}\\,\\text{{N}}$.",
            str(f_val),
        )
        distractores = [
            (
                f"${m + a}\\,\\text{{N}}$",
                "Sumó la masa y la aceleración en vez de multiplicarlas.",
                str(m + a),
            ),
            (
                f"${f_val * 2}\\,\\text{{N}}$",
                "Duplicó el producto $ma$ sin justificación física.",
                str(f_val * 2),
            ),
            (
                f"${m * 10}\\,\\text{{N}}$",
                "Calculó el peso del cuerpo ($mg$) en lugar de la fuerza horizontal necesaria.",
                str(m * 10),
            ),
            (
                f"${f_val - a}\\,\\text{{N}}$",
                "Error aritmético en el producto de masa por aceleración.",
                str(f_val - a),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="dinamica-leyes-newton",
                examen_slug=examen,
                concepto_clave="segunda-ley-fuerza-requerida",
                es_variacion=es_var,
                enunciado_md=(
                    f"¿Qué fuerza neta horizontal se requiere para acelerar un carro de ${m}\\,\\text{{kg}}$ "
                    f"a razón de ${a}\\,\\text{{m/s}}^2$ sin fricción?"
                ),
                estimulo_tipo="ninguno",
                estimulo_contenido=None,
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Aplica $F = ma = ({m}\\,\\text{{kg}})({a}\\,\\text{{m/s}}^2) = {f_val}\\,\\text{{N}}$.",
                tiempo_objetivo_seg=35,
                sympy_spec=SympyCheckSpec(
                    tipo="fisica",
                    expresion_fuente=f"{m}*{a}",
                    expresion_correcta=str(f_val),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Trabajo y energía — Grupo 1: Energía cinética (base + 2 variaciones)
    casos_ec = [
        ("fis-ec-base", "unam-area-4", False, 2, 6, 3),
        ("fis-ec-var1", "ipn-area-1", True, 4, 5, 1),
        ("fis-ec-var2", "uam-cad", True, 6, 4, 2),
    ]
    for slug, examen, es_var, m, v, pos in casos_ec:
        ec = (m * v * v) // 2
        correcta = (
            f"${ec}\\,\\text{{J}}$",
            f"Sustituye en $E_c = \\frac{{1}}{{2}}mv^2 = \\frac{{1}}{{2}}({m})({v}^2) = {ec}\\,\\text{{J}}$.",
            str(ec),
        )
        distractores = [
            (
                f"${m * v * v}\\,\\text{{J}}$",
                "Olvidó dividir entre $2$ en la fórmula de energía cinética.",
                str(m * v * v),
            ),
            (
                f"${m * v}\\,\\text{{J}}$",
                "Calculó la cantidad de movimiento $p = mv$ sin elevar la rapidez al cuadrado.",
                str(m * v),
            ),
            (
                f"${(m * v) // 2}\\,\\text{{J}}$",
                "Usó $\\frac{1}{2}mv$ olvidando elevar al cuadrado la rapidez.",
                str((m * v) // 2),
            ),
            (
                f"${ec + 10}\\,\\text{{J}}$",
                "Error aritmético al multiplicar la masa por el cuadrado de la rapidez.",
                str(ec + 10),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="trabajo-energia-estatica",
                examen_slug=examen,
                concepto_clave="energia-cinetica-traslacional",
                es_variacion=es_var,
                enunciado_md=f"Calcula la energía cinética de una partícula de ${m}\\,\\text{{kg}}$ que se mueve con una rapidez de ${v}\\,\\text{{m/s}}$.",
                estimulo_tipo="latex",
                estimulo_contenido=r"E_c = \frac{1}{2} m v^2",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Eleva la rapidez al cuadrado: ${v}^2 = {v * v}$. "
                    f"2. Multiplica por la masa y divide entre 2: $E_c = \\frac{{1}}{{2}}({m})({v * v}) = {ec}\\,\\text{{J}}$."
                ),
                tiempo_objetivo_seg=45,
                sympy_spec=SympyCheckSpec(
                    tipo="fisica",
                    expresion_fuente=f"Rational(1,2)*{m}*{v}**2",
                    expresion_correcta=str(ec),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Trabajo y energía — Grupo 2: Energía potencial gravitacional (base + 2 variaciones)
    casos_ep = [
        ("fis-ep-base", "unam-area-4", False, 3, 5, 0),
        ("fis-ep-var1", "ipn-area-1", True, 4, 7, 2),
        ("fis-ep-var2", "uam-cad", True, 5, 6, 3),
    ]
    for slug, examen, es_var, m, h, pos in casos_ep:
        ep = m * 10 * h
        correcta = (
            f"${ep}\\,\\text{{J}}$",
            f"Aplica $E_p = mgh = ({m})(10)({h}) = {ep}\\,\\text{{J}}$.",
            str(ep),
        )
        distractores = [
            (
                f"${m * h}\\,\\text{{J}}$",
                "Olvidó multiplicar por la aceleración gravitacional $g = 10\\,\\text{m/s}^2$.",
                str(m * h),
            ),
            (
                f"${ep // 2}\\,\\text{{J}}$",
                "Aplicó un factor $\\frac{1}{2}$ que pertenece a la energía cinética, no a la potencial.",
                str(ep // 2),
            ),
            (
                f"${m * 10 + h}\\,\\text{{J}}$",
                "Sumó el peso con la altura en lugar de multiplicarlos.",
                str(m * 10 + h),
            ),
            (
                f"${ep + 10}\\,\\text{{J}}$",
                "Error de cálculo al multiplicar masa, gravedad y altura.",
                str(ep + 10),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="trabajo-energia-estatica",
                examen_slug=examen,
                concepto_clave="energia-potencial-gravitacional",
                es_variacion=es_var,
                enunciado_md=(
                    f"Una caja de ${m}\\,\\text{{kg}}$ se eleva a una altura de ${h}\\,\\text{{m}}$ respecto al suelo. "
                    "Con $g = 10\\,\\text{m/s}^2$, ¿cuál es su energía potencial gravitacional?"
                ),
                estimulo_tipo="ninguno",
                estimulo_contenido=None,
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Sustituye en $E_p = mgh = ({m}\\,\\text{{kg}})(10\\,\\text{{m/s}}^2)({h}\\,\\text{{m}}) = {ep}\\,\\text{{J}}$.",
                tiempo_objetivo_seg=40,
                sympy_spec=SympyCheckSpec(
                    tipo="fisica",
                    expresion_fuente=f"{m}*10*{h}",
                    expresion_correcta=str(ep),
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def _generar_quimica() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Estructura atómica — Grupo 1: Neutrones (A - Z) (base + 2 variaciones)
    casos_neu = [
        ("qui-neu-base", "unam-area-4", False, "sodio", 11, 23, 1),
        ("qui-neu-var1", "ipn-area-1", True, "cloro", 17, 35, 3),
        ("qui-neu-var2", "unam-area-4", True, "aluminio", 13, 27, 0),
    ]
    for slug, examen, es_var, elem, z, a, pos in casos_neu:
        n = a - z
        correcta = (
            f"${n}$ neutrones",
            f"El número de neutrones se obtiene restando $N = A - Z = {a} - {z} = {n}$.",
            str(n),
        )
        distractores = [
            (
                f"${z}$ neutrones",
                f"${z}$ corresponde al número de protones ($Z$), no al de neutrones.",
                str(z),
            ),
            (
                f"${a}$ neutrones",
                f"${a}$ es el número de masa (protones más neutrones), no solo neutrones.",
                str(a),
            ),
            (
                f"${a + z}$ neutrones",
                "Sumó el número de masa y el número atómico en lugar de restarlos.",
                str(a + z),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="estructura-atomica-enlace",
                examen_slug=examen,
                concepto_clave="calculo-neutrones-nucleo",
                es_variacion=es_var,
                enunciado_md=f"Un átomo neutro de {elem} tiene número atómico $Z = {z}$ y número de masa $A = {a}$. ¿Cuántos neutrones contiene su núcleo?",
                estimulo_tipo="latex",
                estimulo_contenido=rf"A = {a},\quad Z = {z}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Aplica $N = A - Z = {a} - {z} = {n}$ neutrones.",
                tiempo_objetivo_seg=35,
                sympy_spec=SympyCheckSpec(
                    tipo="quimica",
                    expresion_fuente=f"{a} - {z}",
                    expresion_correcta=str(n),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Estructura atómica — Grupo 2: Electrones en iones (base + 2 variaciones)
    casos_ion = [
        ("qui-ion-base", "unam-area-4", False, "\\text{Mg}^{2+}", 12, 2, 2),
        ("qui-ion-var1", "ipn-area-1", True, "\\text{O}^{2-}", 8, -2, 0),
        ("qui-ion-var2", "ipn-area-1", True, "\\text{Al}^{3+}", 13, 3, 1),
    ]
    for slug, examen, es_var, ion_tex, z, carga, pos in casos_ion:
        elec = z - carga
        accion = f"pierde ${carga}$" if carga > 0 else f"gana ${abs(carga)}$"
        correcta = (
            f"${elec}$ electrones",
            f"Un ion con carga ${carga:+d}$ {accion} electrones respecto a $Z={z}$, quedando $e^- = {z} - ({carga}) = {elec}$.",
            str(elec),
        )
        distractores = [
            (
                f"${z + carga}$ electrones",
                "Invirtió el signo de la carga: los cationes pierden electrones y los aniones los ganan.",
                str(z + carga),
            ),
            (
                f"${z}$ electrones",
                f"${z}$ es el número de electrones del átomo neutro, sin aplicar la carga del ion.",
                str(z),
            ),
            (
                f"${elec + 1}$ electrones",
                "Error de conteo en la diferencia entre protones y carga neta.",
                str(elec + 1),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="estructura-atomica-enlace",
                examen_slug=examen,
                concepto_clave="electrones-en-iones",
                es_variacion=es_var,
                enunciado_md=f"Si el número atómico es $Z = {z}$, ¿cuántos electrones posee el ion ${ion_tex}$?",
                estimulo_tipo="latex",
                estimulo_contenido=rf"{ion_tex}\quad (Z = {z})",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Usa $e^- = Z - \\text{{carga}} = {z} - ({carga}) = {elec}$ electrones.",
                tiempo_objetivo_seg=40,
                sympy_spec=SympyCheckSpec(
                    tipo="quimica",
                    expresion_fuente=f"{z} - ({carga})",
                    expresion_correcta=str(elec),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Estequiometría — Grupo 1: Moles a partir de gramos (base + 2 variaciones)
    casos_mol = [
        ("qui-mol-base", "unam-area-4", False, "\\text{H}_2\\text{O}", 18, 90, 0),
        ("qui-mol-var1", "ipn-area-1", True, "\\text{CO}_2", 44, 132, 2),
        ("qui-mol-var2", "ipn-area-1", True, "\\text{NaOH}", 40, 160, 3),
    ]
    for slug, examen, es_var, sust, mm, masa, pos in casos_mol:
        moles = masa // mm
        correcta = (
            f"${moles}\\,\\text{{mol}}$",
            f"Divide la masa entre la masa molar: $n = \\frac{{{masa}}}{{{mm}}} = {moles}\\,\\text{{mol}}$.",
            str(moles),
        )
        distractores = [
            (
                f"${masa * mm}\\,\\text{{mol}}$",
                "Multiplicó la masa por la masa molar en vez de dividir.",
                str(masa * mm),
            ),
            (
                f"${moles + 1}\\,\\text{{mol}}$",
                "Error de división al convertir gramos a moles.",
                str(moles + 1),
            ),
            (
                f"${masa - mm}\\,\\text{{mol}}$",
                "Restó la masa molar a la masa dada en lugar de aplicar $n = m/M$.",
                str(masa - mm),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="estequiometria-reacciones",
                examen_slug=examen,
                concepto_clave="conversion-masa-a-moles",
                es_variacion=es_var,
                enunciado_md=f"¿Cuántos moles hay en ${masa}\\,\\text{{g}}$ de ${sust}$ si su masa molar es $M = {mm}\\,\\text{{g/mol}}$?",
                estimulo_tipo="latex",
                estimulo_contenido=r"n = \frac{m}{M}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Sustituye en $n = \\frac{{m}}{{M}} = \\frac{{{masa}}}{{{mm}}} = {moles}\\,\\text{{mol}}$.",
                tiempo_objetivo_seg=40,
                sympy_spec=SympyCheckSpec(
                    tipo="quimica",
                    expresion_fuente=f"{masa} / {mm}",
                    expresion_correcta=str(moles),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Estequiometría — Grupo 2: Molaridad (base + 2 variaciones)
    casos_molar = [
        ("qui-molar-base", "ipn-area-1", False, 6, 2, 1),
        ("qui-molar-var1", "unam-area-4", True, 8, 4, 0),
        ("qui-molar-var2", "ipn-area-1", True, 10, 2, 3),
    ]
    for slug, examen, es_var, moles, vol, pos in casos_molar:
        molaridad = moles // vol
        correcta = (
            f"${molaridad}\\,\\text{{M}}$",
            f"La molaridad es moles entre litros: $M = \\frac{{{moles}}}{{{vol}}} = {molaridad}\\,\\text{{M}}$.",
            str(molaridad),
        )
        distractores = [
            (
                f"${moles * vol}\\,\\text{{M}}$",
                "Multiplicó los moles por el volumen en litros en vez de dividir.",
                str(moles * vol),
            ),
            (
                f"${moles + vol}\\,\\text{{M}}$",
                "Sumó moles y litros sin respetar la definición de concentración molar.",
                str(moles + vol),
            ),
            (
                f"${molaridad + 2}\\,\\text{{M}}$",
                "Error aritmético al calcular el cociente $n/V$.",
                str(molaridad + 2),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="estequiometria-reacciones",
                examen_slug=examen,
                concepto_clave="calculo-concentracion-molar",
                es_variacion=es_var,
                enunciado_md=f"Se disuelven ${moles}\\,\\text{{mol}}$ de soluto hasta completar ${vol}\\,\\text{{L}}$ de disolución acuosa. ¿Cuál es su concentración molar?",
                estimulo_tipo="ninguno",
                estimulo_contenido=None,
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Aplica $M = \\frac{{n}}{{V}} = \\frac{{{moles}\\,\\text{{mol}}}}{{{vol}\\,\\text{{L}}}} = {molaridad}\\,\\text{{M}}$.",
                tiempo_objetivo_seg=35,
                sympy_spec=SympyCheckSpec(
                    tipo="quimica",
                    expresion_fuente=f"{moles} / {vol}",
                    expresion_correcta=str(molaridad),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Química orgánica — Grupo 1: Hidrógenos en alcanos (base + 2 variaciones)
    casos_alc = [
        ("qui-alc-base", "unam-area-4", False, "butano", 4, 2),
        ("qui-alc-var1", "ipn-area-1", True, "hexano", 6, 0),
        ("qui-alc-var2", "ipn-area-1", True, "octano", 8, 1),
    ]
    for slug, examen, es_var, nombre, n, pos in casos_alc:
        h = 2 * n + 2
        correcta = (
            f"${h}$ átomos de hidrógeno",
            f"Los alcanos siguen $C_nH_{{2n+2}}$; con $n={n}$ resulta $2({n})+2 = {h}$.",
            str(h),
        )
        distractores = [
            (
                f"${2 * n}$ átomos de hidrógeno",
                "Usó la fórmula de alquenos ($C_nH_{2n}$) en lugar de la de alcanos.",
                str(2 * n),
            ),
            (
                f"${2 * n - 2}$ átomos de hidrógeno",
                "Usó la fórmula de alquinos ($C_nH_{2n-2}$) en lugar de la de alcanos.",
                str(2 * n - 2),
            ),
            (
                f"${n + 1}$ átomos de hidrógeno",
                "Olvidó multiplicar $n$ por $2$ antes de aplicar la relación de enlaces del alcano.",
                str(n + 1),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="quimica-organica",
                examen_slug=examen,
                concepto_clave="formula-general-alcanos",
                es_variacion=es_var,
                enunciado_md=f"El {nombre} es un alcano lineal de ${n}$ átomos de carbono. ¿Cuántos átomos de hidrógeno contiene su molécula?",
                estimulo_tipo="latex",
                estimulo_contenido=r"C_n H_{2n+2}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Sustituye $n={n}$ en $2n+2$: $2({n})+2 = {h}$ átomos de hidrógeno.",
                tiempo_objetivo_seg=35,
                sympy_spec=SympyCheckSpec(
                    tipo="quimica",
                    expresion_fuente=f"2*{n} + 2",
                    expresion_correcta=str(h),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Química orgánica — Grupo 2: Hidrógenos en alquenos (base + 2 variaciones)
    casos_alq = [
        ("qui-alq-base", "ipn-area-1", False, "propeno", 3, 3),
        ("qui-alq-var1", "unam-area-4", True, "penteno", 5, 1),
        ("qui-alq-var2", "ipn-area-1", True, "hepteno", 7, 2),
    ]
    for slug, examen, es_var, nombre, n, pos in casos_alq:
        h = 2 * n
        correcta = (
            f"${h}$ átomos de hidrógeno",
            f"Un alqueno con un doble enlace sigue $C_nH_{{2n}}$; para $n={n}$ se tienen $2({n})={h}$ hidrógenos.",
            str(h),
        )
        distractores = [
            (
                f"${2 * n + 2}$ átomos de hidrógeno",
                "Corresponde a un alcano saturado ($C_nH_{2n+2}$), no a un alqueno.",
                str(2 * n + 2),
            ),
            (
                f"${2 * n - 2}$ átomos de hidrógeno",
                "Corresponde a un alquino ($C_nH_{2n-2}$), que tiene triple enlace.",
                str(2 * n - 2),
            ),
            (
                f"${n}$ átomos de hidrógeno",
                "Igualó el número de hidrógenos al de carbonos sin aplicar $2n$.",
                str(n),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="quimica-organica",
                examen_slug=examen,
                concepto_clave="formula-general-alquenos",
                es_variacion=es_var,
                enunciado_md=f"El {nombre} es un alqueno acíclico con un doble enlace y ${n}$ carbonos. ¿Cuántos átomos de hidrógeno posee?",
                estimulo_tipo="latex",
                estimulo_contenido=r"C_n H_{2n}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Aplica la fórmula general $C_nH_{{2n}}$ con $n={n}$: $2({n}) = {h}$ hidrógenos.",
                tiempo_objetivo_seg=35,
                sympy_spec=SympyCheckSpec(
                    tipo="quimica",
                    expresion_fuente=f"2*{n}",
                    expresion_correcta=str(h),
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def _generar_escalas_dibujo() -> list[ReactivoDraft]:
    items: list[ReactivoDraft] = []
    # Geometría plana y escalas (UAM CAD, 5 incisos!) — Grupo 1: Reducción (base + 2 variaciones)
    casos_red = [
        ("dib-esc-base", "uam-cad", False, 6, 50, 0),
        ("dib-esc-var1", "uam-cad", True, 8, 50, 2),
        ("dib-esc-var2", "uam-cad", True, 9, 50, 4),
    ]
    for slug, examen, es_var, metros, factor, pos in casos_red:
        cm_plano = (metros * 100) // factor
        correcta = (
            f"${cm_plano}\\,\\text{{cm}}$",
            f"Convierte ${metros}\\,\\text{{m}} = {metros * 100}\\,\\text{{cm}}$ y divide entre ${factor}$: ${cm_plano}\\,\\text{{cm}}$.",
            str(cm_plano),
        )
        distractores = [
            (
                f"${metros * factor}\\,\\text{{cm}}$",
                "Multiplicó por el factor de escala en vez de dividir en una escala de reducción.",
                str(metros * factor),
            ),
            (
                f"${cm_plano * 2}\\,\\text{{cm}}$",
                "Usó la mitad del denominador de la escala al reducir la medida.",
                str(cm_plano * 2),
            ),
            (
                f"${cm_plano + 4}\\,\\text{{cm}}$",
                "Error de conversión entre metros y centímetros antes de aplicar la escala.",
                str(cm_plano + 4),
            ),
            (
                f"${metros}\\,\\text{{cm}}$",
                "Conservó el número en metros directamente como centímetros ignorando el factor de escala.",
                str(metros),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="geometria-plana-escalas",
                examen_slug=examen,
                concepto_clave="escala-reduccion-plano",
                es_variacion=es_var,
                enunciado_md=(
                    f"Un muro arquitectónico mide ${metros}\\,\\text{{m}}$ reales y se representa en un plano "
                    f"a escala $1:{factor}$. ¿Qué longitud tiene en centímetros sobre el plano?"
                ),
                estimulo_tipo="latex",
                estimulo_contenido=rf"\text{{Escala }} 1:{factor}",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=(
                    f"1. Convierte ${metros}\\,\\text{{m}}$ a centímetros: ${metros * 100}\\,\\text{{cm}}$. "
                    f"2. Divide entre el factor ${factor}$: $\\frac{{{metros * 100}}}{{{factor}}} = {cm_plano}\\,\\text{{cm}}$."
                ),
                tiempo_objetivo_seg=45,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"({metros} * 100) / {factor}",
                    expresion_correcta=str(cm_plano),
                    opciones_expresiones=sympy_map,
                ),
            )
        )

    # Grupo 2: Escala de ampliación (UAM CAD, 5 incisos!) (base + 2 variaciones)
    casos_amp = [
        ("dib-amp-base", "uam-cad", False, 12, 5, 1),
        ("dib-amp-var1", "uam-cad", True, 15, 4, 3),
        ("dib-amp-var2", "uam-cad", True, 8, 5, 0),
    ]
    for slug, examen, es_var, mm_real, factor, pos in casos_amp:
        mm_dib = mm_real * factor
        correcta = (
            f"${mm_dib}\\,\\text{{mm}}$",
            f"En escala de ampliación ${factor}:1$ se multiplica la medida real por ${factor}$: ${mm_real}\\times{factor}={mm_dib}\\,\\text{{mm}}$.",
            str(mm_dib),
        )
        distractores = [
            (
                f"${mm_real + factor}\\,\\text{{mm}}$",
                "Sumó el factor de ampliación en lugar de multiplicar la dimensión real.",
                str(mm_real + factor),
            ),
            (
                f"${mm_dib // 2}\\,\\text{{mm}}$",
                "Aplicó la mitad del factor de ampliación indicado.",
                str(mm_dib // 2),
            ),
            (
                f"${mm_dib + 10}\\,\\text{{mm}}$",
                "Error aritmético al multiplicar la dimensión real por el factor.",
                str(mm_dib + 10),
            ),
            (
                f"${mm_real}\\,\\text{{mm}}$",
                "Trató el dibujo como escala natural $1:1$ sin ampliar la pieza.",
                str(mm_real),
            ),
        ]
        opciones, resp, sympy_map = _armar_opciones(examen, pos, correcta, distractores)
        items.append(
            ReactivoDraft(
                slug=slug,
                tema_slug="geometria-plana-escalas",
                examen_slug=examen,
                concepto_clave="escala-ampliacion-detalle",
                es_variacion=es_var,
                enunciado_md=(
                    f"Una pieza industrial mide ${mm_real}\\,\\text{{mm}}$ reales y se dibuja en un plano de "
                    f"detalle a escala ${factor}:1$. ¿Cuántos milímetros mide en el dibujo?"
                ),
                estimulo_tipo="latex",
                estimulo_contenido=rf"\text{{Escala }} {factor}:1",
                opciones=opciones,
                respuesta_correcta=resp,
                desarrollo_paso_a_paso_md=f"1. Multiplica la medida real por el factor de ampliación: ${mm_real} \\times {factor} = {mm_dib}\\,\\text{{mm}}$.",
                tiempo_objetivo_seg=40,
                sympy_spec=SympyCheckSpec(
                    tipo="numerico",
                    expresion_fuente=f"{mm_real} * {factor}",
                    expresion_correcta=str(mm_dib),
                    opciones_expresiones=sympy_map,
                ),
            )
        )
    return items


def obtener_reactivos_exactas_ola_1() -> list[ReactivoDraft]:
    """Devuelve todos los reactivos de ciencias exactas y escalas verificables con SymPy."""
    return [
        *_generar_aritmetica_algebra(),
        *_generar_ecuaciones_funciones(),
        *_generar_geometria_trigonometria(),
        *_generar_geometria_analitica(),
        *_generar_calculo(),
        *_generar_fisica(),
        *_generar_quimica(),
        *_generar_escalas_dibujo(),
    ]
