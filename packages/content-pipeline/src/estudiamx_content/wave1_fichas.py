"""Fichas de concepto verificadas (Ola 1) para los 18 Temas canónicos del MVP."""

from __future__ import annotations

from estudiamx_content.models import FichaConcepto


def _ficha(
    *,
    tema_slug: str,
    titulo: str,
    idea_central: str,
    desarrollo_md: str,
    formula_latex: str | None,
    ejemplo_resuelto_md: str,
    error_tipico: str,
) -> FichaConcepto:
    bloques = [titulo, idea_central, desarrollo_md, ejemplo_resuelto_md, error_tipico]
    palabras = sum(len(b.split()) for b in bloques)
    return FichaConcepto(
        tema_slug=tema_slug,
        titulo=titulo,
        idea_central=idea_central,
        desarrollo_md=desarrollo_md,
        formula_latex=formula_latex,
        ejemplo_resuelto_md=ejemplo_resuelto_md,
        error_tipico=error_tipico,
        palabras_aprox=palabras,
        estado="publicada",
    )


def obtener_fichas_ola_1() -> list[FichaConcepto]:
    """Devuelve las 18 Fichas de concepto (una por cada Tema canónico de 0003)."""
    return [
        # 1. Aritmética y álgebra básica
        _ficha(
            tema_slug="aritmetica-algebra-basica",
            titulo="Aritmética, leyes de exponentes y factorización",
            idea_central=(
                "Dominar la jerarquía de operaciones, las leyes de exponentes y los productos notables "
                "permite simplificar expresiones algebraicas en segundos sin cometer errores de signo."
            ),
            desarrollo_md=(
                "En los exámenes de UNAM, IPN, UAM e INBAL casi ningún problema pregunta teoría pura de "
                "aritmética; en cambio, exige operar fracciones, potencias y polinomios con precisión bajo "
                "presión de tiempo. Respeta siempre el orden: paréntesis internos, potencias y raíces, "
                "multiplicación y división de izquierda a derecha, y al final sumas y restas. Para potencias "
                "con la misma base, al multiplicar se suman los exponentes, al dividir se restan y al elevar "
                "una potencia a otra se multiplican. En álgebra, reconocer al vuelo un factor común, una "
                "diferencia de cuadrados o un trinomio cuadrado perfecto evita desarrollos largos y reduce "
                "las fallas de cálculo en temas posteriores como ecuaciones y cálculo."
            ),
            formula_latex=r"a^m \cdot a^n = a^{m+n},\quad (a+b)(a-b)=a^2-b^2,\quad (a\pm b)^2=a^2\pm 2ab+b^2",
            ejemplo_resuelto_md=(
                "Simplifica $\\frac{x^2 - 9}{x^2 + 6x + 9}$ para $x \\neq -3$. "
                "Paso 1: factoriza el numerador como diferencia de cuadrados: $(x-3)(x+3)$. "
                "Paso 2: reconoce el trinomio cuadrado perfecto en el denominador: $(x+3)^2$. "
                "Paso 3: cancela el factor común $(x+3)$ y obtén $\\frac{x-3}{x+3}$."
            ),
            error_tipico=(
                "Distribuir el exponente sobre una suma como si $(a+b)^2$ fuera igual a $a^2+b^2$, "
                "olvidando el doble producto $2ab$, o cancelar términos que están sumando en lugar de multiplicar."
            ),
        ),
        # 2. Ecuaciones, desigualdades y funciones
        _ficha(
            tema_slug="ecuaciones-y-funciones",
            titulo="Ecuaciones lineales, cuadráticas, desigualdades y dominio",
            idea_central=(
                "Resolver una ecuación o desigualdad consiste en aislar la incógnita conservando la "
                "equivalencia lógica, y en funciones implica identificar qué valores reales puede tomar la entrada."
            ),
            desarrollo_md=(
                "En ecuaciones lineales se despeja agrupando términos semejantes; en cuadráticas de la forma "
                "$ax^2+bx+c=0$ conviene intentar factorización directa primero y usar la fórmula general "
                "cuando las raíces no son enteras. El discriminante $\\Delta = b^2 - 4ac$ indica sin resolver "
                "si hay dos raíces reales distintas ($\\Delta>0$), una raíz doble ($\\Delta=0$) o ninguna real "
                "($\\Delta<0$). En desigualdades lineales rige la misma mecánica, excepto que multiplicar o "
                "dividir ambos lados por un número negativo invierte el sentido del signo. Para determinar el "
                "dominio de una función real, excluye valores que anulen denominadores o generen radicandos "
                "negativos en raíces de índice par."
            ),
            formula_latex=r"x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a},\qquad \Delta = b^2 - 4ac",
            ejemplo_resuelto_md=(
                "Resuelve $3 - 2x \\le 11$. Paso 1: resta $3$ en ambos lados para obtener $-2x \\le 8$. "
                "Paso 2: divide entre $-2$ e invierte la desigualdad: $x \\ge -4$. "
                "En notación de intervalo, el conjunto solución es $[-4, \\infty)$."
            ),
            error_tipico=(
                "Dividir entre un coeficiente negativo en una desigualdad sin voltear el símbolo $\\le$ o $\\ge$, "
                "o sustituir mal el signo de $b$ en $-b$ dentro de la fórmula general."
            ),
        ),
        # 3. Geometría euclidiana y trigonometría
        _ficha(
            tema_slug="geometria-y-trigonometria",
            titulo="Triángulos, teorema de Pitágoras y razones trigonométricas",
            idea_central=(
                "Las relaciones angulares y las razones trigonométricas permiten calcular longitudes y "
                "alturas inaccesibles usando únicamente un ángulo agudo y un lado conocido."
            ),
            desarrollo_md=(
                "En geometría plana recuerda tres invariantes: los ángulos internos de un triángulo suman "
                "$180^\\circ$, dos triángulos semejantes mantienen lados proporcionales y en todo triángulo "
                "rectángulo el cuadrado de la hipotenusa equivale a la suma de los cuadrados de los catetos. "
                "Sobre un ángulo agudo $\\theta$, define seno como cateto opuesto entre hipotenusa, coseno "
                "como cateto adyacente entre hipotenusa y tangente como opuesto entre adyacente. Memorizar "
                "los valores exactos de $30^\\circ$, $45^\\circ$ y $60^\\circ$, junto con la identidad "
                "pitagórica $\\sin^2\\theta + \\cos^2\\theta = 1$, resuelve la mayoría de los reactivos de "
                "UNAM, IPN y UAM sin calculadora."
            ),
            formula_latex=r"c^2 = a^2 + b^2,\quad \sin\theta = \frac{\text{op}}{\text{hip}},\quad \cos\theta = \frac{\text{ady}}{\text{hip}},\quad \tan\theta = \frac{\text{op}}{\text{ady}}",
            ejemplo_resuelto_md=(
                "Un triángulo rectángulo tiene catetos $6$ y $8$. Paso 1: aplica Pitágoras: "
                "$c = \\sqrt{6^2 + 8^2} = \\sqrt{36 + 64} = \\sqrt{100} = 10$. "
                "Paso 2: si $\\theta$ es el ángulo opuesto al lado de longitud $6$, entonces "
                "$\\sin\\theta = \\frac{6}{10} = \\frac{3}{5}$ y $\\cos\\theta = \\frac{8}{10} = \\frac{4}{5}$."
            ),
            error_tipico=(
                "Intercambiar cateto opuesto y cateto adyacente cuando el triángulo aparece rotado, o "
                "aplicar Pitágoras sumando el cuadrado de la hipotenusa con un cateto en lugar de restarlo."
            ),
        ),
        # 4. Geometría analítica
        _ficha(
            tema_slug="geometria-analitica",
            titulo="Recta, pendiente, distancia entre puntos y cónicas básicas",
            idea_central=(
                "La geometría analítica traduce figuras del plano en ecuaciones algebraicas donde cada "
                "coeficiente tiene una interpretación geométrica directa."
            ),
            desarrollo_md=(
                "Dados dos puntos $P_1(x_1, y_1)$ y $P_2(x_2, y_2)$, la distancia entre ellos nace del teorema "
                "de Pitágoras y la pendiente $m$ mide el cambio vertical por cada unidad horizontal. Dos rectas "
                "son paralelas si tienen la misma pendiente ($m_1 = m_2$) y perpendiculares si sus pendientes "
                "cumplen $m_1 m_2 = -1$. En la ecuación pendiente-ordenada $y = mx + b$, $b$ indica el cruce con "
                "el eje vertical. Para circunferencias con centro $(h,k)$ y radio $r$, la forma ordinaria "
                "$(x-h)^2 + (y-k)^2 = r^2$ permite leer centro y radio de inmediato; si aparece en forma "
                "general, completa cuadrados para identificar la cónica."
            ),
            formula_latex=r"m = \frac{y_2 - y_1}{x_2 - x_1},\quad d = \sqrt{(x_2-x_1)^2 + (y_2-y_1)^2},\quad (x-h)^2+(y-k)^2=r^2",
            ejemplo_resuelto_md=(
                "Halla la ecuación de la recta con pendiente $m = 2$ que pasa por $(1, 5)$. "
                "Paso 1: usa la forma punto-pendiente: $y - 5 = 2(x - 1)$. "
                "Paso 2: desarrolla y despeja $y$: $y = 2x - 2 + 5 = 2x + 3$. "
                "Su ordenada al origen es $b = 3$."
            ),
            error_tipico=(
                "Leer el centro de $(x+3)^2 + (y-2)^2 = 16$ como $(3, -2)$ en vez de $(-3, 2)$, "
                "o tomar $16$ como el radio sin sacar raíz cuadrada ($r=4$)."
            ),
        ),
        # 5. Cálculo diferencial e integral
        _ficha(
            tema_slug="calculo-diferencial-integral",
            titulo="Límites, reglas de derivación e integral definida básica",
            idea_central=(
                "La derivada mide la razón de cambio instantánea o pendiente tangente de una curva, "
                "mientras que la integral acumula el área neta bajo la gráfica en un intervalo."
            ),
            desarrollo_md=(
                "En exámenes de ingreso como IPN Área 1 y UNAM, el cálculo se centra en límites algebraicos "
                "factorizables, derivadas de polinomios, regla de la cadena y áreas mediante el teorema "
                "fundamental del cálculo. Al evaluar un límite de forma $0/0$, factoriza para cancelar el "
                "factor problemático antes de sustituir. Para derivar potencias baja el exponente como "
                "coeficiente y réstale uno; recuerda que la derivada de una constante es cero. Los puntos "
                "críticos donde hay máximos o mínimos ocurren donde $f'(x)=0$. Para integrar $x^n$ con "
                "$n \\neq -1$, suma uno al exponente y divide entre el nuevo exponente."
            ),
            formula_latex=r"\frac{d}{dx}(x^n) = n x^{n-1},\qquad \int_a^b f(x)\,dx = F(b) - F(a)",
            ejemplo_resuelto_md=(
                "Calcula $\\int_0^2 (3x^2 + 2x)\\,dx$. Paso 1: halla una antiderivada término a término: "
                "$F(x) = x^3 + x^2$. Paso 2: evalúa en los límites superior e inferior: "
                "$F(2) - F(0) = (2^3 + 2^2) - (0) = 8 + 4 = 12$."
            ),
            error_tipico=(
                "Confundir la regla de derivación con la de integración (multiplicar por el exponente al "
                "integrar) o restar $F(a) - F(b)$ invirtiendo los límites de integración."
            ),
        ),
        # 6. Cinemática y vectores
        _ficha(
            tema_slug="cinematica",
            titulo="MRU, MRUA, caída libre y descomposición de vectores",
            idea_central=(
                "La cinemática describe el movimiento en función del tiempo distinguiendo claramente entre "
                "velocidad constante (aceleración nula) y aceleración uniforme."
            ),
            desarrollo_md=(
                "Antes de elegir una fórmula, verifica si la aceleración es cero o constante. En el movimiento "
                "rectilíneo uniforme (MRU), la velocidad no cambia y el desplazamiento es simplemente "
                "$\\Delta x = v\\,t$. En el movimiento rectilíneo uniformemente acelerado (MRUA) —incluida la "
                "caída libre con $g \\approx 9.8\\,\\text{m/s}^2$ o $10\\,\\text{m/s}^2$ según indique el "
                "reactivo— la velocidad cambia linealmente con el tiempo. En gráficas velocidad-tiempo ($v$-$t$), "
                "la pendiente representa la aceleración y el área bajo la curva equivale al desplazamiento. "
                "Para vectores en el plano, descompón cada vector en componentes $x$ e $y$ antes de sumar."
            ),
            formula_latex=r"v_f = v_0 + a t,\qquad \Delta x = v_0 t + \frac{1}{2} a t^2,\qquad v_f^2 = v_0^2 + 2 a \Delta x",
            ejemplo_resuelto_md=(
                "Un móvil parte del reposo ($v_0 = 0$) con aceleración constante $a = 3\\,\\text{m/s}^2$ "
                "durante $t = 4\\,\\text{s}$. Paso 1: identifica los datos y la incógnita $\\Delta x$. "
                "Paso 2: sustituye en $\\Delta x = v_0 t + \\frac{1}{2}at^2 = 0 + \\frac{1}{2}(3)(4^2) = 24\\,\\text{m}$."
            ),
            error_tipico=(
                "Mezclar unidades sin convertir (por ejemplo, km/h con segundos) u olvidar el factor "
                "$\\frac{1}{2}$ en el término cuadrático $\\frac{1}{2}at^2$."
            ),
        ),
        # 7. Dinámica y leyes de Newton
        _ficha(
            tema_slug="dinamica-leyes-newton",
            titulo="Leyes de Newton, fuerza neta y fricción",
            idea_central=(
                "La aceleración de un cuerpo depende exclusivamente de la fuerza neta (suma vectorial de "
                "todas las fuerzas aplicadas) dividida entre su masa."
            ),
            desarrollo_md=(
                "La primera ley establece que si la fuerza neta es cero, el objeto permanece en reposo o en "
                "movimiento rectilíneo uniforme; no hace falta una fuerza para mantener velocidad constante. "
                "La segunda ley vincula la fuerza resultante con la aceleración mediante $\\sum \\vec{F} = m\\vec{a}$, "
                "por lo que siempre conviene dibujar primero un diagrama de cuerpo libre separando fuerzas "
                "horizontales y verticales. La tercera ley indica que las fuerzas de acción y reacción tienen "
                "igual magnitud y dirección opuesta, pero actúan sobre cuerpos distintos y por eso no se "
                "cancelan entre sí. La fricción cinética siempre se opone al movimiento relativo."
            ),
            formula_latex=r"\sum \vec{F} = m\vec{a},\qquad P = mg,\qquad f_k = \mu_k N",
            ejemplo_resuelto_md=(
                "Sobre un bloque de $5\\,\\text{kg}$ se aplica una fuerza horizontal de $28\\,\\text{N}$ "
                "mientras la fricción opuesta es de $8\\,\\text{N}$. Paso 1: calcula la fuerza neta: "
                "$F_{\\text{neta}} = 28 - 8 = 20\\,\\text{N}$. Paso 2: despeja la aceleración: "
                "$a = \\frac{F_{\\text{neta}}}{m} = \\frac{20}{5} = 4\\,\\text{m/s}^2$."
            ),
            error_tipico=(
                "Dividir la fuerza aplicada entre la masa ignorando la fricción o el peso, o confundir "
                "masa (kg) con peso (N) al leer el enunciado."
            ),
        ),
        # 8. Trabajo, energía y estática
        _ficha(
            tema_slug="trabajo-energia-estatica",
            titulo="Trabajo mecánico, energía cinética y potencial, y equilibrio",
            idea_central=(
                "En ausencia de fuerzas no conservativas como la fricción, la energía mecánica total se "
                "conserva y transforma entre energía cinética y potencial sin necesidad de calcular el tiempo."
            ),
            desarrollo_md=(
                "El trabajo mecánico realizado por una fuerza constante depende solo de la componente paralela "
                "al desplazamiento: $W = F d \\cos\\theta$. Si la fuerza es perpendicular al desplazamiento "
                "($\\theta = 90^\\circ$), el trabajo es cero. La energía cinética depende del cuadrado de la "
                "rapidez ($E_c = \\frac{1}{2}mv^2$), mientras que la energía potencial gravitacional depende "
                "de la altura respecto a un nivel de referencia ($E_p = mgh$). En estática, un cuerpo rígido "
                "está en equilibrio completo cuando la suma de fuerzas es cero y la suma de torcas "
                "($\\tau = F r \\sin\\theta$) respecto a cualquier pivote también es cero."
            ),
            formula_latex=r"W = F d \cos\theta,\qquad E_c = \frac{1}{2}mv^2,\qquad E_p = mgh",
            ejemplo_resuelto_md=(
                "Un objeto de $2\\,\\text{kg}$ se mueve a $6\\,\\text{m/s}$. Paso 1: sustituye en la fórmula "
                "de energía cinética: $E_c = \\frac{1}{2}(2)(6^2)$. Paso 2: eleva primero la rapidez al "
                "cuadrado ($36$) y multiplica por $1$, obteniendo $E_c = 36\\,\\text{J}$."
            ),
            error_tipico=(
                "Olvidar elevar al cuadrado la velocidad en $E_c = \\frac{1}{2}mv^2$ o asignar trabajo "
                "distinto de cero a la fuerza normal cuando el bloque se desliza horizontalmente."
            ),
        ),
        # 9. Estructura atómica y enlace químico
        _ficha(
            tema_slug="estructura-atomica-enlace",
            titulo="Número atómico, configuración electrónica y enlace químico",
            idea_central=(
                "El número de protones define la identidad del elemento, mientras que los electrones de "
                "valencia determinan si formará enlace iónico, covalente o metálico."
            ),
            desarrollo_md=(
                "En todo átomo neutro, el número atómico $Z$ equivale al número de protones y al de electrones; "
                "el número de masa $A$ es la suma de protones y neutrones ($N = A - Z$). Los isótopos de un "
                "mismo elemento comparten $Z$ pero difieren en $N$. Los electrones de la capa más externa "
                "(valencia) gobiernan la reactividad química y tienden a completar el octeto. Cuando un metal "
                "transfiere electrones a un no metal con gran diferencia de electronegatividad se forma un "
                "enlace iónico; cuando dos no metales comparten pares de electrones se forma un enlace "
                "covalente (polar o no polar según su diferencia de electronegatividad)."
            ),
            formula_latex=r"A = Z + N,\qquad \text{carga neta} = p^+ - e^-",
            ejemplo_resuelto_md=(
                "Un átomo neutro tiene $Z = 17$ y $A = 35$. Paso 1: identifica protones y electrones: "
                "$p^+ = 17$ y $e^- = 17$. Paso 2: calcula neutrones: $N = A - Z = 35 - 17 = 18$. "
                "Si gana un electrón forma el anión $\\text{Cl}^-$ con $18$ electrones y carga $-1$."
            ),
            error_tipico=(
                "Restar protones en lugar de sumar o restar electrones al formar iones, o creer que un "
                "catión positivo ganó electrones en vez de perderlos."
            ),
        ),
        # 10. Estequiometría y reacciones químicas
        _ficha(
            tema_slug="estequiometria-reacciones",
            titulo="Mol, masa molar, balanceo y concentración molar",
            idea_central=(
                "El mol es el puente cuantitativo entre los gramos medidos en el laboratorio y las "
                "proporciones exactas de moléculas en una ecuación química balanceada."
            ),
            desarrollo_md=(
                "La ley de conservación de la masa exige que el número de átomos de cada elemento sea igual "
                "en reactivos y productos: balancea siempre cambiando coeficientes estequiométricos, nunca "
                "los subíndices de las fórmulas. Para convertir gramos a moles divide entre la masa molar "
                "($n = m / M$). Una vez en moles, aplica la razón molar de la ecuación balanceada para pasar "
                "de una sustancia a otra. En disoluciones acuosas, la molaridad ($M$) expresa los moles de "
                "soluto por cada litro de disolución total; recuerda convertir mililitros a litros dividiendo "
                "entre $1000$."
            ),
            formula_latex=r"n = \frac{m}{M},\qquad \text{Molaridad} = \frac{n_{\text{soluto}}}{V_{\text{L}}}",
            ejemplo_resuelto_md=(
                "¿Cuántos moles hay en $90\\,\\text{g}$ de agua ($\\text{H}_2\\text{O}$, $M = 18\\,\\text{g/mol}$)? "
                "Paso 1: verifica masa y masa molar en gramos. Paso 2: divide $n = \\frac{90}{18} = 5\\,\\text{mol}$. "
                "Si esos $5\\,\\text{mol}$ se disuelven hasta $2\\,\\text{L}$, la molaridad es $2.5\\,\\text{M}$."
            ),
            error_tipico=(
                "Usar directamente gramos en la proporción estequiométrica sin pasar antes a moles, "
                "o dividir entre mililitros en lugar de litros al calcular molaridad."
            ),
        ),
        # 11. Química orgánica y grupos funcionales
        _ficha(
            tema_slug="quimica-organica",
            titulo="Hidrocarburos, grupos funcionales y nomenclatura IUPAC",
            idea_central=(
                "Las propiedades químicas de un compuesto orgánico dependen sobre todo de su grupo funcional "
                "y del tipo de enlace carbono-carbono en su cadena principal."
            ),
            desarrollo_md=(
                "El carbono es tetravalente y forma cuatro enlaces covalentes. Los hidrocarburos alifáticos "
                "se clasifican según sus enlaces en alcanos (simples, fórmula general $\\text{C}_n\\text{H}_{2n+2}$), "
                "alquenos (al menos un doble enlace, $\\text{C}_n\\text{H}_{2n}$) y alquinos (al menos un triple "
                "enlace, $\\text{C}_n\\text{H}_{2n-2}$). En compuestos oxigenados distingue de inmediato el grupo "
                "hidroxilo ($-\\text{OH}$, alcoholes), el carbonilo terminal ($-\\text{CHO}$, aldehídos), el "
                "carbonilo interno ($-\\text{CO}-$, cetonas) y el carboxilo ($-\\text{COOH}$, ácidos carboxílicos). "
                "Al nombrar con IUPAC, elige la cadena más larga que contenga el grupo funcional prioritario."
            ),
            formula_latex=r"\text{Alcanos: } C_nH_{2n+2},\quad \text{Alquenos: } C_nH_{2n},\quad \text{Alquinos: } C_nH_{2n-2}",
            ejemplo_resuelto_md=(
                "Determina la fórmula molecular del buteno ($n = 4$, un doble enlace). "
                "Paso 1: identifica que el sufijo '-eno' corresponde a un alqueno. "
                "Paso 2: aplica $C_nH_{2n}$ con $n=4$: $C_4H_{2(4)} = C_4H_8$. "
                "Comprueba que cada carbono completa exactamente cuatro enlaces."
            ),
            error_tipico=(
                "Confundir aldehídos ($-\\text{CHO}$ en extremo de cadena) con cetonas ($-\\text{CO}-$ en "
                "carbono secundario) o contar mal el número de carbonos al elegir una cadena recta en vez "
                "de la más larga."
            ),
        ),
        # 12. Arte clásico, medieval y mesoamericano
        _ficha(
            tema_slug="arte-clasico-y-prehispanico",
            titulo="Arte clásico grecolatino, medieval y arquitectura mesoamericana",
            idea_central=(
                "Cada tradición artística responde a su cosmovisión: proporción humana en Grecia, "
                "ingeniería cívica en Roma, simbolismo teocéntrico en la Edad Media y orden cósmico en Mesoamérica."
            ),
            desarrollo_md=(
                "En la arquitectura griega distingue los tres órdenes por su capitel: dórico (sobrio, sin basa), "
                "jónico (volutas en espiral) y corintio (hojas de acanto). Roma incorporó el arco de medio punto, "
                "la bóveda de cañón y el hormigón para obras públicas. Durante la Edad Media, el románico empleó "
                "muros gruesos y arcos de medio punto, mientras que el gótico introdujo arcos apuntados, bóvedas "
                "de crucería y arbotantes para abrir grandes vitrales. En Mesoamérica, el horizonte clásico "
                "destaca por el sistema constructivo talud-tablero de Teotihuacan, las estelas y bóveda falsa "
                "maya, y la integración de escultura monumental al espacio ritual."
            ),
            formula_latex=None,
            ejemplo_resuelto_md=(
                "Si una lámina muestra un basamento piramidal con un cuerpo inclinado inferior rematado por "
                "un panel vertical enmarcado con molduras, identifica el recurso como sistema talud-tablero. "
                "Ese rasgo arquitectónico es característico del periodo Clásico teotihuacano y se difundió "
                "a sitios como Monte Albán y Tikal."
            ),
            error_tipico=(
                "Confundir el arco de medio punto (románico y romano) con el arco apuntado u ojival "
                "(exclusivo del gótico), o atribuir la bóveda de cañón verdadera a la arquitectura maya "
                "cuando esta empleó arco falso por aproximación de hiladas."
            ),
        ),
        # 13. Renacimiento, Barroco y arte novohispano
        _ficha(
            tema_slug="renacimiento-barroco-colonial",
            titulo="Renacimiento, Barroco europeo y arte novohispano",
            idea_central=(
                "Mientras el Renacimiento busca equilibrio, simetría y perspectiva lineal racional, el Barroco "
                "apuesta por el dramatismo, las diagonales dinámicas y el contraste intenso de luz y sombra."
            ),
            desarrollo_md=(
                "El Renacimiento (siglos XV y XVI) recuperó el humanismo clásico y sistematizó la perspectiva "
                "lineal cónica con punto de fuga central (Brunelleschi, Alberti, Leonardo y Rafael), logrando "
                "composiciones serenas y proporcionadas. En el siglo XVII, el Barroco rompió esa calma mediante "
                "composiciones abiertas en diagonal, movimiento teatral y tenebrismo o claroscuro acusado "
                "(Caravaggio, Bernini, Velázquez). En la Nueva España, el arte colonial fusionó modelos "
                "europeos con mano de obra y sensibilidad indígena (arte tequitqui en el siglo XVI), evolucionando "
                "hacia el barroco salomónico y el churrigueresco con columnas estípite y retablos dorados."
            ),
            formula_latex=None,
            ejemplo_resuelto_md=(
                "Al analizar una pintura con iluminación focal lateral, fondo casi negro, figuras en escorzo "
                "y fuerte carga emocional, descarta el equilibrio renacentista y clasifícala como Barroco "
                "tenebrista. Si en una fachada novohispana observas pilastras en forma de pirámide truncada "
                "invertida, se trata de estípites propios del barroco churrigueresco."
            ),
            error_tipico=(
                "Clasificar cualquier obra religiosa como medieval o confundir la columna salomónica "
                "(fuste helicoidal en espiral) con el estípite (pilastra de cuerpos geométricos superpuestos "
                "en pirámide invertida)."
            ),
        ),
        # 14. Vanguardias, arte contemporáneo y semiótica visual
        _ficha(
            tema_slug="arte-moderno-contemporaneo",
            titulo="Vanguardias del siglo XX, muralismo mexicano y semiótica visual",
            idea_central=(
                "Las vanguardias rompieron la imitación fiel de la realidad para explorar forma, concepto "
                "y signo, desplazando el énfasis del objeto mimético al lenguaje visual y su significado."
            ),
            desarrollo_md=(
                "A inicios del siglo XX, el cubismo fragmentó el volumen en múltiples puntos de vista simultáneos, "
                "el futurismo exaltó velocidad y dinamismo, el dadaísmo cuestionó la institución artística con el "
                "ready-made de Duchamp, el surrealismo exploró el inconsciente y el neoplasticismo (Mondrian) "
                "redujo la pintura a líneas ortogonales y colores primarios. En México, el muralismo (Rivera, "
                "Orozco y Siqueiros) llevó el arte al espacio público con narrativa histórica y social. Desde la "
                "semiótica de Peirce, distingue ícono (semejanza visual), índice (huella o causa física) y "
                "símbolo (convención cultural aprendida)."
            ),
            formula_latex=None,
            ejemplo_resuelto_md=(
                "Una señal de tránsito con la silueta de un peatón funciona como ícono por semejanza; "
                "el humo visible a lo lejos actúa como índice del fuego; y la palabra escrita 'PARE' o un "
                "octágono rojo operan como símbolos porque dependen de una convención social acordada."
            ),
            error_tipico=(
                "Llamar 'símbolo' a cualquier imagen o dibujo sin verificar si la relación con su referente "
                "es por parecido visual (ícono), conexión física directa (índice) o regla cultural (símbolo)."
            ),
        ),
        # 15. Geometría plana, tipos de línea y escalas
        _ficha(
            tema_slug="geometria-plana-escalas",
            titulo="Escalas normalizadas, acotación y construcciones geométricas",
            idea_central=(
                "Una escala expresa la razón constante entre la medida en el dibujo y la medida real del "
                "objeto; aplicarla correctamente evita distorsiones en planos y maquetas."
            ),
            desarrollo_md=(
                "En dibujo técnico y diseño (UAM CAD), la escala se escribe como Dibujo : Realidad. Una escala "
                "de reducción como $1:50$ significa que $1\\,\\text{cm}$ en el plano equivale a $50\\,\\text{cm}$ "
                "reales ($0.5\\,\\text{m}$); una escala de ampliación como $5:1$ representa el objeto cinco "
                "veces más grande que su tamaño real; $1:1$ es escala natural. Respecto al lenguaje gráfico, "
                "las líneas continuas gruesas trazan contornos visibles, las líneas segmentadas indican aristas "
                "ocultas y las líneas de trazo y punto señalan ejes de simetría o centros de circunferencia."
            ),
            formula_latex=r"\text{Escala} = \frac{\text{Medida en dibujo}}{\text{Medida real}},\qquad d_{\text{real}} = d_{\text{dibujo}} \cdot E",
            ejemplo_resuelto_md=(
                "Un muro mide $6\\,\\text{m}$ reales y se traza en un plano a escala $1:50$. "
                "Paso 1: convierte $6\\,\\text{m}$ a centímetros: $600\\,\\text{cm}$. "
                "Paso 2: divide entre el factor de reducción $50$: $\\frac{600}{50} = 12\\,\\text{cm}$ en el plano."
            ),
            error_tipico=(
                "Multiplicar en lugar de dividir al pasar de medida real a medida en plano con escala de "
                "reducción, o mezclar metros con centímetros sin homogeneizar unidades antes de operar."
            ),
        ),
        # 16. Perspectiva, vistas ortogonales y volumen
        _ficha(
            tema_slug="perspectiva-vistas-volumen",
            titulo="Proyección ortogonal, isometría y percepción espacial 3D",
            idea_central=(
                "Interpretar un volumen tridimensional exige alinear consistentemente sus vistas ortogonales "
                "(alzado, planta y perfil) y distinguir aristas visibles de aristas ocultas."
            ),
            desarrollo_md=(
                "En el sistema diédrico y ortogonal, un objeto se proyecta perpendicularmente sobre tres planos: "
                "el alzado (vista frontal) muestra ancho y alto, la planta (vista superior) muestra ancho y "
                "profundidad, y el perfil lateral muestra profundidad y alto. Las dimensiones compartidas deben "
                "coincidir exactamente entre vistas. En la proyección isométrica, los tres ejes espaciales "
                "forman ángulos iguales de $120^\\circ$ entre sí (los ejes horizontales se inclinan $30^\\circ$ "
                "respecto a la horizontal) y las aristas paralelas nunca convergen, a diferencia de la "
                "perspectiva cónica donde las líneas de profundidad fugan hacia uno o más puntos en el horizonte."
            ),
            formula_latex=None,
            ejemplo_resuelto_md=(
                "Para verificar si una vista superior (planta) corresponde a un sólido escalonado isométrico, "
                "cuenta primero los niveles de altura y sus cambios de plano: cada escalón horizontal genera "
                "una línea divisoria visible en la planta, y el contorno exterior debe coincidir con el "
                "ancho y profundidad totales del bloque base."
            ),
            error_tipico=(
                "Rotar mentalmente la vista lateral en el sentido equivocado (confundir perfil izquierdo "
                "con derecho) o suponer que las aristas paralelas se juntan en una proyección isométrica."
            ),
        ),
        # 17. Lógica, falacias y argumentación
        _ficha(
            tema_slug="logica-y-argumentacion",
            titulo="Estructura del argumento, validez deductiva y falacias",
            idea_central=(
                "Un argumento deductivo es válido cuando su conclusión se sigue necesariamente de las premisas, "
                "con independencia de si cada premisa es verdadera en los hechos."
            ),
            desarrollo_md=(
                "Todo argumento se compone de premisas (razones que apoyan) y una conclusión (tesis defendida). "
                "La validez evalúa la forma lógica: en el modus ponens ($P \\to Q$, $P$, por tanto $Q$) y en "
                "el modus tollens ($P \\to Q$, $\\neg Q$, por tanto $\\neg P$), es imposible que las premisas "
                "sean verdaderas y la conclusión falsa. En contraste, las falacias informales persuaden sin "
                "sustento lógico: ad hominem (ataca a la persona en lugar del argumento), ad verecundiam "
                "(apela a una autoridad irrelevante), ad populum (apela a la mayoría) y falso dilema "
                "(reduce opciones múltiples a solo dos extremos)."
            ),
            formula_latex=r"(P \to Q) \land P \vdash Q \quad\text{(Modus Ponens)},\qquad (P \to Q) \land \neg Q \vdash \neg P \quad\text{(Modus Tollens)}",
            ejemplo_resuelto_md=(
                "Analiza: 'No debemos considerar la propuesta ambiental de Luis porque ayer llegó tarde a "
                "la junta'. Paso 1: identifica qué ataca la premisa (la puntualidad personal de Luis, no la "
                "viabilidad de la propuesta). Paso 2: clasifícalo como falacia ad hominem circunstancial."
            ),
            error_tipico=(
                "Confundir validez lógica con verdad material (un argumento puede ser formalmente válido "
                "aunque tenga premisas falsas) o confundir afirmar el consecuente con modus ponens."
            ),
        ),
        # 18. Estética, ética y problemas del conocimiento
        _ficha(
            tema_slug="estetica-y-etica",
            titulo="Corrientes epistemológicas, ética normativa y categorías estéticas",
            idea_central=(
                "La filosofía distingue cómo conocemos (epistemología), cómo justificamos el deber moral "
                "(ética) y cómo valoramos la experiencia sensible y artística (estética)."
            ),
            desarrollo_md=(
                "En teoría del conocimiento, el racionalismo (Descartes) sostiene que la razón y las ideas "
                "innatas fundan el saber seguro; el empirismo (Locke, Hume) afirma que todo conocimiento "
                "procede de la experiencia sensible; y el criticismo de Kant sintetiza ambos al señalar que "
                "la experiencia aporta el contenido y la razón estructura sus condiciones. En ética, distingue "
                "la ética de la virtud (Aristóteles, búsqueda de la eudaimonía mediante el justo medio), la "
                "ética deontológica (Kant, el imperativo categórico y el deber por el deber) y el utilitarismo "
                "(Bentham, Mill, maximizar el bienestar colectivo). En estética, diferencia lo bello, lo sublime "
                "(desmesura que impone asombro) y lo trágico."
            ),
            formula_latex=None,
            ejemplo_resuelto_md=(
                "Si un reactivo describe una decisión tomada únicamente porque cumple una norma universalizable "
                "sin importar las consecuencias favorables o adversas, identifica la postura como ética "
                "deontológica kantiana y descarta el utilitarismo, que evalúa el acto por sus resultados."
            ),
            error_tipico=(
                "Confundir el criticismo kantiano con el escepticismo radical o mezclar la ética deontológica "
                "(centrada en el deber y la intención) con el consecuencialismo utilitarista."
            ),
        ),
    ]
