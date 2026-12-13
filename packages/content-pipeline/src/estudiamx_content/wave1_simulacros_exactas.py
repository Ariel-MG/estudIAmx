"""Ampliación del banco de Simulacros (Ola 1) — Ciencias exactas y Razonamiento Matemático."""

from __future__ import annotations

from estudiamx_content.models import ReactivoDraft, SympyCheckSpec
from estudiamx_content.svg_assets import (
    svg_diagrama_fuerzas,
    svg_recta_cartesiana,
    svg_triangulo_rectangulo,
)
from estudiamx_content.wave1_exactas import _armar_opciones


def _sim_matematicas_para_examen(examen_slug: str, prefijo: str, cantidad: int) -> list[ReactivoDraft]:
    """Genera `cantidad` reactivos variados de Matemáticas verificados con SymPy."""
    items: list[ReactivoDraft] = []
    # 5 familias de ejercicios rotando por los 5 temas de Matemáticas
    for idx in range(cantidad):
        tipo = idx % 5
        es_var = idx >= 5
        pos = idx % (5 if examen_slug == "uam-cad" else 4)

        if tipo == 0:
            # Aritmética y álgebra: evaluación de polinomio lineal / ley de signos
            a = 2 + (idx % 5)
            b = 3 + ((idx // 5) % 4)
            c = 1 + (idx % 3)
            x0 = 2 + (idx % 4)
            val = a * (x0 + b) - c * x0
            correcta = (
                f"${val}$",
                f"Evalúa el paréntesis: ${a}({x0}+{b}) - {c}({x0}) = {a * (x0 + b)} - {c * x0} = {val}$.",
                str(val),
            )
            distractores = [
                (f"${a * x0 + b - c * x0}$", "Olvidó distribuir el coeficiente sobre el segundo sumando del paréntesis.", str(a * x0 + b - c * x0)),
                (f"${a * (x0 + b) + c * x0}$", "Sumó el último término en lugar de restarlo.", str(a * (x0 + b) + c * x0)),
                (f"${val + a}$", "Error aritmético al sumar dentro del paréntesis.", str(val + a)),
                (f"${val - 1}$", "Error de signo al simplificar el término constante final.", str(val - 1)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-mat-alg-{idx + 1:02d}",
                    tema_slug="aritmetica-algebra-basica",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-jerarquia-algebraica-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Calcula el valor numérico de ${a}(x + {b}) - {c}x$ cuando $x = {x0}$.",
                    estimulo_tipo="latex",
                    estimulo_contenido=rf"{a}(x + {b}) - {c}x,\quad x = {x0}",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=(
                        f"1. Sustituye $x={x0}$: ${a}({x0}+{b}) - {c}({x0})$. "
                        f"2. Opera paréntesis y producto: ${a * (x0 + b)} - {c * x0} = {val}$."
                    ),
                    tiempo_objetivo_seg=45,
                    sympy_spec=SympyCheckSpec(
                        tipo="numerico",
                        expresion_fuente=f"{a}*({x0} + {b}) - {c}*{x0}",
                        expresion_correcta=str(val),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        elif tipo == 1:
            # Ecuaciones lineales: a*x - b = c
            a = 2 + (idx % 4)
            sol = 3 + ((idx // 5) % 6)
            b = 4 + (idx % 5)
            c = a * sol - b
            correcta = (
                f"$x = {sol}$",
                f"Suma ${b}$ en ambos lados para obtener ${a}x = {c + b}$ y divide entre ${a}$: $x = {sol}$.",
                str(sol),
            )
            distractores = [
                (f"$x = {sol + 2}$", "Error al sumar el término independiente en el segundo miembro.", str(sol + 2)),
                (f"$x = {sol - 2}$", "Restó el término independiente en lugar de sumarlo.", str(sol - 2)),
                (f"$x = {c + b}$", f"Despejó ${a}x = {c + b}$ pero omitió dividir entre ${a}$.", str(c + b)),
                (f"$x = {-sol}$", "Invirtió el signo de la solución al dividir.", str(-sol)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-mat-ec-{idx + 1:02d}",
                    tema_slug="ecuaciones-y-funciones",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-ecuacion-lineal-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Resuelve para $x$ la ecuación lineal ${a}x - {b} = {c}$.",
                    estimulo_tipo="latex",
                    estimulo_contenido=rf"{a}x - {b} = {c}",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Suma ${b}$: ${a}x = {c + b}$. 2. Divide entre ${a}$: $x = {sol}$.",
                    tiempo_objetivo_seg=45,
                    sympy_spec=SympyCheckSpec(
                        tipo="ecuacion",
                        expresion_fuente=f"{a}*x - {b} = {c}",
                        expresion_correcta=str(sol),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        elif tipo == 2:
            # Geometría y trigonometría: perímetro y área de triángulo rectángulo (ternas escaladas)
            k = 1 + ((idx // 5) % 4)
            base_ternas = [(3, 4, 5), (5, 12, 13), (8, 15, 17)]
            ca, cb, ch = base_ternas[(idx // 3) % len(base_ternas)]
            a, b, c = ca * k, cb * k, ch * k
            area = (a * b) // 2
            correcta = (
                f"${area}\\,\\text{{u}}^2$",
                f"El área del triángulo rectángulo es $\\frac{{{a}\\cdot{b}}}{{2}} = {area}\\,\\text{{u}}^2$.",
                str(area),
            )
            distractores = [
                (f"${a * b}\\,\\text{{u}}^2$", "Multiplicó los catetos sin dividir entre 2.", str(a * b)),
                (f"${area + c}\\,\\text{{u}}^2$", "Sumó la hipotenusa al semiproducto de los catetos por error.", str(area + c)),
                (f"${area + a}\\,\\text{{u}}^2$", "Sumó uno de los catetos al resultado del área.", str(area + a)),
                (f"${area + b}\\,\\text{{u}}^2$", "Error aritmético en el semiproducto de los catetos.", str(area + b)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-mat-geo-{idx + 1:02d}",
                    tema_slug="geometria-y-trigonometria",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-area-triangulo-rectangulo-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Calcula el área del triángulo rectángulo con catetos ${a}$ y ${b}$ e hipotenusa ${c}$.",
                    estimulo_tipo="svg",
                    estimulo_contenido=svg_triangulo_rectangulo(a, b, str(c)),
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Usa $A = \\frac{{\\text{{base}}\\cdot\\text{{altura}}}}{{2}} = \\frac{{{a}\\cdot{b}}}{{2}} = {area}\\,\\text{{u}}^2$.",
                    tiempo_objetivo_seg=45,
                    sympy_spec=SympyCheckSpec(
                        tipo="numerico",
                        expresion_fuente=f"Rational(1, 2) * {a} * {b}",
                        expresion_correcta=str(area),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        elif tipo == 3:
            # Geometría analítica: ordenada al origen b de y = m*x + b pasando por (x1, y1)
            m = 2 + (idx % 3)
            x1 = 1 + ((idx // 5) % 4)
            b = -2 + (idx % 5)
            y1 = m * x1 + b
            correcta = (
                f"$b = {b}$",
                f"Sustituye $({x1}, {y1})$ en $y = {m}x + b$: ${y1} = {m}({x1}) + b \\implies b = {b}$.",
                str(b),
            )
            distractores = [
                (f"$b = {y1 + m * x1}$", "Sumó $m x_1$ en lugar de restarlo al despejar $b$.", str(y1 + m * x1)),
                (f"$b = {b + 2}$", "Error aritmético al evaluar $y_1 - m x_1$.", str(b + 2)),
                (f"$b = {b - 3}$", "Confundió las coordenadas $x_1$ e $y_1$ al despejar.", str(b - 3)),
                (f"$b = {b - 1}$", "Error de signo al restar $m x_1$ de la ordenada.", str(b - 1)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-mat-ana-{idx + 1:02d}",
                    tema_slug="geometria-analitica",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-ordenada-origen-recta-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Una recta tiene pendiente $m = {m}$ y pasa por el punto $({x1}, {y1})$. ¿Cuál es su ordenada al origen $b$?",
                    estimulo_tipo="svg",
                    estimulo_contenido=svg_recta_cartesiana(m, b),
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Aplica $y = mx + b$: ${y1} = {m}({x1}) + b$. 2. Despeja: $b = {y1} - {m * x1} = {b}$.",
                    tiempo_objetivo_seg=50,
                    sympy_spec=SympyCheckSpec(
                        tipo="ecuacion",
                        variable="b",
                        expresion_fuente=f"{m}*{x1} + b = {y1}",
                        expresion_correcta=str(b),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        else:
            # Cálculo: derivada evaluada en un punto f(x) = a*x^2 + b*x
            a = 2 + (idx % 4)
            b = 3 + ((idx // 5) % 5)
            x0 = 2 + (idx % 3)
            val = 2 * a * x0 + b
            correcta = (
                f"${val}$",
                f"Deriva $f'(x) = {2 * a}x + {b}$ y evalúa en $x={x0}$: ${2 * a}({x0}) + {b} = {val}$.",
                str(val),
            )
            distractores = [
                (f"${a * x0 * x0 + b * x0}$", "Evaluó $f(x_0)$ directamente sin derivar primero.", str(a * x0 * x0 + b * x0)),
                (f"${a * x0 + b}$", "Olvidó multiplicar por el exponente 2 al derivar $ax^2$.", str(a * x0 + b)),
                (f"${2 * a * x0}$", f"Omitió la derivada del término lineal ${b}x$.", str(2 * a * x0)),
                (f"${val + 2}$", "Error aritmético al sustituir el punto en la derivada.", str(val + 2)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-mat-cal-{idx + 1:02d}",
                    tema_slug="calculo-diferencial-integral",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-derivada-evaluada-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Si $f(x) = {a}x^2 + {b}x$, determina el valor de la derivada $f'({x0})$.",
                    estimulo_tipo="latex",
                    estimulo_contenido=rf"f(x) = {a}x^2 + {b}x,\quad f'({x0}) = ?",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Deriva: $f'(x) = {2 * a}x + {b}$. 2. Evalúa en $x={x0}$: $f'({x0}) = {2 * a}({x0}) + {b} = {val}$.",
                    tiempo_objetivo_seg=50,
                    sympy_spec=SympyCheckSpec(
                        tipo="numerico",
                        expresion_fuente=f"2*{a}*{x0} + {b}",
                        expresion_correcta=str(val),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
    return items


def _sim_fisica_para_examen(examen_slug: str, prefijo: str, cantidad: int) -> list[ReactivoDraft]:
    """Genera `cantidad` reactivos variados de Física verificados con SymPy."""
    items: list[ReactivoDraft] = []
    for idx in range(cantidad):
        tipo = idx % 3
        es_var = idx >= 3
        pos = idx % (5 if examen_slug == "uam-cad" else 4)

        if tipo == 0:
            # Cinemática MRU: distancia = v * t
            v = 4 + (idx % 6) * 2
            t = 3 + ((idx // 3) % 5)
            d = v * t
            correcta = (
                f"${d}\\,\\text{{m}}$",
                f"En MRU la velocidad es constante: $d = v\\cdot t = ({v})({t}) = {d}\\,\\text{{m}}$.",
                str(d),
            )
            distractores = [
                (f"${v + t}\\,\\text{{m}}$", "Sumó rapidez y tiempo en lugar de multiplicarlos.", str(v + t)),
                (f"${d // 2}\\,\\text{{m}}$", "Aplicó un factor $\\frac{1}{2}$ propio de aceleración constante, no de MRU.", str(d // 2)),
                (f"${d + v}\\,\\text{{m}}$", "Contó un segundo extra al multiplicar $v\\cdot t$.", str(d + v)),
                (f"${d * 2}\\,\\text{{m}}$", "Duplicó innecesariamente el desplazamiento recorrido.", str(d * 2)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-fis-cin-{idx + 1:02d}",
                    tema_slug="cinematica",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-mru-distancia-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Un tren se desplaza en línea recta a velocidad constante de ${v}\\,\\text{{m/s}}$ durante ${t}\\,\\text{{s}}$. ¿Qué distancia recorre?",
                    estimulo_tipo="latex",
                    estimulo_contenido=r"d = v \cdot t",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Aplica $d = v\\cdot t = ({v}\\,\\text{{m/s}})({t}\\,\\text{{s}}) = {d}\\,\\text{{m}}$.",
                    tiempo_objetivo_seg=40,
                    sympy_spec=SympyCheckSpec(
                        tipo="fisica",
                        expresion_fuente=f"{v}*{t}",
                        expresion_correcta=str(d),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        elif tipo == 1:
            # Dinámica con diagrama SVG: F - f = m * a
            m = 3 + (idx % 4)
            a = 2 + ((idx // 3) % 4)
            fric = 6 + (idx % 3) * 2
            f_ap = m * a + fric
            correcta = (
                f"${a}\\,\\text{{m/s}}^2$",
                f"Fuerza neta ${f_ap} - {fric} = {m * a}\\,\\text{{N}}$; entonces $a = \\frac{{{m * a}}}{{{m}}} = {a}\\,\\text{{m/s}}^2$.",
                str(a),
            )
            distractores = [
                (f"${m * a}\\,\\text{{m/s}}^2$", f"Calculó la fuerza neta sin dividir entre la masa ${m}\\,\\text{{kg}}$.", str(m * a)),
                (f"${a + 2}\\,\\text{{m/s}}^2$", "No restó la fricción opuesta al movimiento.", str(a + 2)),
                (f"${a + 1}\\,\\text{{m/s}}^2$", "Error aritmético al dividir la fuerza neta entre la masa.", str(a + 1)),
                (f"${f_ap}\\,\\text{{m/s}}^2$", "Tomó directamente la fuerza aplicada como aceleración.", str(f_ap)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-fis-din-{idx + 1:02d}",
                    tema_slug="dinamica-leyes-newton",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-newton-aceleracion-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Un bloque de ${m}\\,\\text{{kg}}$ recibe una fuerza horizontal de ${f_ap}\\,\\text{{N}}$ y una fricción opuesta de ${fric}\\,\\text{{N}}$. ¿Cuál es su aceleración?",
                    estimulo_tipo="svg",
                    estimulo_contenido=svg_diagrama_fuerzas(m, f_ap, fric),
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. $F_{{\\text{{neta}}}} = {f_ap} - {fric} = {m * a}\\,\\text{{N}}$. 2. $a = \\frac{{{m * a}}}{{{m}}} = {a}\\,\\text{{m/s}}^2$.",
                    tiempo_objetivo_seg=50,
                    sympy_spec=SympyCheckSpec(
                        tipo="fisica",
                        expresion_fuente=f"({f_ap} - {fric}) / {m}",
                        expresion_correcta=str(a),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        else:
            # Trabajo mecánico paralelo: W = F * d
            fza = 10 + (idx % 5) * 5
            dist = 4 + ((idx // 3) % 4)
            w = fza * dist
            correcta = (
                f"${w}\\,\\text{{J}}$",
                f"Como la fuerza es paralela al desplazamiento ($\\cos 0^\\circ = 1$), $W = F\\cdot d = ({fza})({dist}) = {w}\\,\\text{{J}}$.",
                str(w),
            )
            distractores = [
                (f"${fza + dist}\\,\\text{{J}}$", "Sumó fuerza y distancia en lugar de multiplicarlas.", str(fza + dist)),
                (f"${w // 2}\\,\\text{{J}}$", "Dividió entre 2 confundiendo trabajo constante con energía cinética.", str(w // 2)),
                (f"${w + fza}\\,\\text{{J}}$", "Error aritmético al multiplicar fuerza por desplazamiento.", str(w + fza)),
                (f"${w * 2}\\,\\text{{J}}$", "Duplicó el trabajo realizado por la fuerza constante.", str(w * 2)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-fis-tra-{idx + 1:02d}",
                    tema_slug="trabajo-energia-estatica",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-trabajo-mecanico-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Una fuerza constante horizontal de ${fza}\\,\\text{{N}}$ desplaza un cuerpo ${dist}\\,\\text{{m}}$ en su misma dirección. ¿Qué trabajo mecánico realiza?",
                    estimulo_tipo="latex",
                    estimulo_contenido=r"W = F \cdot d \cdot \cos 0^\circ",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Sustituye en $W = F\\cdot d = ({fza}\\,\\text{{N}})({dist}\\,\\text{{m}}) = {w}\\,\\text{{J}}$.",
                    tiempo_objetivo_seg=40,
                    sympy_spec=SympyCheckSpec(
                        tipo="fisica",
                        expresion_fuente=f"{fza}*{dist}",
                        expresion_correcta=str(w),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
    return items


def _sim_quimica_para_examen(examen_slug: str, prefijo: str, cantidad: int) -> list[ReactivoDraft]:
    """Genera `cantidad` reactivos variados de Química verificados con SymPy."""
    items: list[ReactivoDraft] = []
    for idx in range(cantidad):
        tipo = idx % 3
        es_var = idx >= 3
        pos = idx % 4

        if tipo == 0:
            # Número de masa A = Z + N
            z = 6 + idx * 2
            n = z + 1
            a = z + n
            correcta = (
                f"$A = {a}$",
                f"El número de masa es la suma de protones y neutrones: $A = Z + N = {z} + {n} = {a}$.",
                str(a),
            )
            distractores = [
                (f"$A = {z}$", f"${z}$ corresponde solo al número de protones ($Z$).", str(z)),
                (f"$A = {n}$", f"${n}$ corresponde únicamente al número de neutrones ($N$).", str(n)),
                (f"$A = {a + 2}$", "Error de suma al combinar protones y neutrones.", str(a + 2)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-qui-est-{idx + 1:02d}",
                    tema_slug="estructura-atomica-enlace",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-numero-masa-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Un isótopo posee ${z}$ protones y ${n}$ neutrones en su núcleo. ¿Cuál es su número de masa $A$?",
                    estimulo_tipo="latex",
                    estimulo_contenido=r"A = Z + N",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Suma protones y neutrones: $A = {z} + {n} = {a}$.",
                    tiempo_objetivo_seg=35,
                    sympy_spec=SympyCheckSpec(
                        tipo="quimica",
                        expresion_fuente=f"{z} + {n}",
                        expresion_correcta=str(a),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        elif tipo == 1:
            # Masa en gramos a partir de moles: m = n * M
            n_mol = 2 + (idx % 4)
            mm = 18 + (idx % 3) * 10
            masa = n_mol * mm
            correcta = (
                f"${masa}\\,\\text{{g}}$",
                f"Multiplica moles por masa molar: $m = n\\cdot M = ({n_mol})({mm}) = {masa}\\,\\text{{g}}$.",
                str(masa),
            )
            distractores = [
                (f"${mm + n_mol}\\,\\text{{g}}$", "Sumó moles y masa molar en lugar de multiplicarlos.", str(mm + n_mol)),
                (f"${masa + mm}\\,\\text{{g}}$", "Consideró un mol adicional al multiplicar.", str(masa + mm)),
                (f"${masa - n_mol}\\,\\text{{g}}$", "Error aritmético en el producto $n\\cdot M$.", str(masa - n_mol)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-qui-mol-{idx + 1:02d}",
                    tema_slug="estequiometria-reacciones",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-moles-a-gramos-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"¿Qué masa en gramos corresponde a ${n_mol}\\,\\text{{mol}}$ de un compuesto cuya masa molar es $M = {mm}\\,\\text{{g/mol}}$?",
                    estimulo_tipo="latex",
                    estimulo_contenido=r"m = n \cdot M",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Multiplica $m = ({n_mol}\\,\\text{{mol}})({mm}\\,\\text{{g/mol}}) = {masa}\\,\\text{{g}}$.",
                    tiempo_objetivo_seg=40,
                    sympy_spec=SympyCheckSpec(
                        tipo="quimica",
                        expresion_fuente=f"{n_mol}*{mm}",
                        expresion_correcta=str(masa),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        else:
            # Alquinos: C_n H_{2n-2}
            n = 3 + (idx % 6)
            h = 2 * n - 2
            correcta = (
                f"${h}$ hidrógenos",
                f"Los alquinos siguen $C_nH_{{2n-2}}$; para $n={n}$ resulta $2({n}) - 2 = {h}$.",
                str(h),
            )
            distractores = [
                (f"${2 * n}$ hidrógenos", "Corresponde a un alqueno ($C_nH_{2n}$), no a un alquino.", str(2 * n)),
                (f"${2 * n + 2}$ hidrógenos", "Corresponde a un alcano saturado ($C_nH_{2n+2}$).", str(2 * n + 2)),
                (f"${n + 1}$ hidrógenos", "Olvidó duplicar el número de carbonos antes de restar 2.", str(n + 1)),
            ]
            opciones, resp, sympy_map = _armar_opciones(examen_slug, pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-{prefijo}-qui-org-{idx + 1:02d}",
                    tema_slug="quimica-organica",
                    examen_slug=examen_slug,
                    concepto_clave=f"sim-formula-alquinos-{prefijo}",
                    es_variacion=es_var,
                    enunciado_md=f"Un alquino acíclico con un triple enlace tiene ${n}$ átomos de carbono. ¿Cuántos átomos de hidrógeno posee?",
                    estimulo_tipo="latex",
                    estimulo_contenido=r"C_n H_{2n-2}",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Aplica $2n-2$ con $n={n}$: $2({n})-2 = {h}$ hidrógenos.",
                    tiempo_objetivo_seg=35,
                    sympy_spec=SympyCheckSpec(
                        tipo="quimica",
                        expresion_fuente=f"2*{n} - 2",
                        expresion_correcta=str(h),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
    return items


def _sim_razonamiento_matematico_uam(cantidad: int = 20) -> list[ReactivoDraft]:
    """Genera 20 reactivos de Razonamiento Matemático para UAM CAD (5 incisos A-E, SymPy)."""
    items: list[ReactivoDraft] = []
    for idx in range(cantidad):
        tipo = idx % 2
        es_var = idx >= 2
        pos = idx % 5

        if tipo == 0:
            # Sucesión aritmética: a1, a1+d, a1+2d, a1+3d, ¿cuál sigue?
            a1 = 3 + idx
            d = 4 + (idx % 5)
            t1, t2, t3, t4 = a1, a1 + d, a1 + 2 * d, a1 + 3 * d
            t5 = a1 + 4 * d
            correcta = (
                f"${t5}$",
                f"La diferencia constante es $+{d}$; al sumar ${d}$ a ${t4}$ se obtiene ${t5}$.",
                str(t5),
            )
            distractores = [
                (f"${t5 + 1}$", "Error de suma de una unidad al prolongar la sucesión.", str(t5 + 1)),
                (f"${t5 - 2}$", "Subestimó la diferencia constante entre términos consecutivos.", str(t5 - 2)),
                (f"${t4 + 2 * d}$", "Saltó al sexto término en lugar de calcular el quinto.", str(t4 + 2 * d)),
                (f"${t4 + d - 1}$", "Sumó una diferencia menor a la razón real de la serie.", str(t4 + d - 1)),
            ]
            opciones, resp, sympy_map = _armar_opciones("uam-cad", pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-uam-rm-ser-{idx + 1:02d}",
                    tema_slug="series-proporciones-logica-simbolica",
                    examen_slug="uam-cad",
                    concepto_clave="sim-uam-sucesion-aritmetica",
                    es_variacion=es_var,
                    enunciado_md=f"¿Qué número continúa lógicamente la sucesión ${t1},\\,{t2},\\,{t3},\\,{t4},\\,\\dots$?",
                    estimulo_tipo="latex",
                    estimulo_contenido=rf"{t1},\; {t2},\; {t3},\; {t4},\; ?",
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=f"1. Observa que cada término aumenta en ${d}$. 2. Suma ${t4} + {d} = {t5}$.",
                    tiempo_objetivo_seg=40,
                    sympy_spec=SympyCheckSpec(
                        tipo="numerico",
                        expresion_fuente=f"{a1} + 4*{d}",
                        expresion_correcta=str(t5),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
        else:
            # Proporcionalidad directa (regla de tres)
            unidades_base = 3 + (idx % 4)
            costo_unitario = 7 + (idx % 5) * 2
            costo_base = unidades_base * costo_unitario
            unidades_obj = unidades_base + 4
            costo_obj = unidades_obj * costo_unitario
            correcta = (
                f"\\${costo_obj}",
                f"Cada unidad cuesta $\\frac{{{costo_base}}}{{{unidades_base}}} = {costo_unitario}$; por ${unidades_obj}$ unidades son ${costo_obj}$.",
                str(costo_obj),
            )
            distractores = [
                (f"\\${costo_obj + costo_unitario}", "Calculó una unidad adicional de más.", str(costo_obj + costo_unitario)),
                (f"\\${costo_obj - costo_unitario}", "Calculó una unidad menos de las solicitadas.", str(costo_obj - costo_unitario)),
                (f"\\${costo_base + unidades_obj}", "Sumó las unidades al costo inicial en lugar de aplicar proporcionalidad.", str(costo_base + unidades_obj)),
                (f"\\${costo_obj + 5}", "Error aritmético al multiplicar el costo unitario.", str(costo_obj + 5)),
            ]
            opciones, resp, sympy_map = _armar_opciones("uam-cad", pos, correcta, distractores)
            items.append(
                ReactivoDraft(
                    slug=f"sim-uam-rm-prop-{idx + 1:02d}",
                    tema_slug="series-proporciones-logica-simbolica",
                    examen_slug="uam-cad",
                    concepto_clave="sim-uam-proporcionalidad-directa",
                    es_variacion=es_var,
                    enunciado_md=(
                        f"Si ${unidades_base}$ pliegos de papel algodón cuestan \\${costo_base} manteniendo "
                        f"el mismo precio unitario, ¿cuánto costarán ${unidades_obj}$ pliegos?"
                    ),
                    estimulo_tipo="ninguno",
                    estimulo_contenido=None,
                    opciones=opciones,
                    respuesta_correcta=resp,
                    desarrollo_paso_a_paso_md=(
                        f"1. Precio unitario: $\\frac{{{costo_base}}}{{{unidades_base}}} = {costo_unitario}$. "
                        f"2. Multiplica por ${unidades_obj}$: ${unidades_obj} \\times {costo_unitario} = {costo_obj}$."
                    ),
                    tiempo_objetivo_seg=45,
                    sympy_spec=SympyCheckSpec(
                        tipo="numerico",
                        expresion_fuente=f"({costo_base} / {unidades_base}) * {unidades_obj}",
                        expresion_correcta=str(costo_obj),
                        opciones_expresiones=sympy_map,
                    ),
                )
            )
    return items


def obtener_reactivos_simulacros_exactas() -> list[ReactivoDraft]:
    """Reúne todos los reactivos de ciencias exactas y RM para el seed de Simulacros."""
    return [
        # UNAM Área 4 (4 incisos): +14 Mat, +6 Fis, +6 Qui
        *_sim_matematicas_para_examen("unam-area-4", "unam", 14),
        *_sim_fisica_para_examen("unam-area-4", "unam", 6),
        *_sim_quimica_para_examen("unam-area-4", "unam", 6),
        # IPN Área 1 (4 incisos): +28 Mat, +12 Fis, +6 Qui
        *_sim_matematicas_para_examen("ipn-area-1", "ipn", 28),
        *_sim_fisica_para_examen("ipn-area-1", "ipn", 12),
        *_sim_quimica_para_examen("ipn-area-1", "ipn", 6),
        # UAM CAD (5 incisos): +4 Mat, +4 Fis, +20 Razonamiento Matemático
        *_sim_matematicas_para_examen("uam-cad", "uam", 4),
        *_sim_fisica_para_examen("uam-cad", "uam", 4),
        *_sim_razonamiento_matematico_uam(20),
        # INBAL Artes Visuales (4 incisos): +28 Mat
        *_sim_matematicas_para_examen("inbal-esmeralda-av", "inbal", 28),
    ]
