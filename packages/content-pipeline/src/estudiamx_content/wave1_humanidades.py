"""Reactivos verificados (Ola 1) para Historia del Arte, Percepción Espacial 3D y Filosofía."""

from __future__ import annotations

from estudiamx_content.models import ClaveOpcion, EstimuloTipo, OpcionReactivo, ReactivoDraft
from estudiamx_content.svg_assets import (
    svg_abstraccion_geometrica,
    svg_perspectiva_renacentista,
    svg_solido_isometrico_escalonado,
    svg_talud_tablero,
    svg_vistas_ortogonales_prisma,
)

CLAVES_4: tuple[ClaveOpcion, ...] = ("A", "B", "C", "D")
CLAVES_5: tuple[ClaveOpcion, ...] = ("A", "B", "C", "D", "E")


def _crear_reactivo_conceptual(
    *,
    slug: str,
    tema_slug: str,
    examen_slug: str,
    concepto_clave: str,
    es_variacion: bool,
    enunciado_md: str,
    estimulo_tipo: EstimuloTipo,
    estimulo_contenido: str | None,
    correcta_pos: int,
    correcta: tuple[str, str],
    distractores: list[tuple[str, str]],
    desarrollo_paso_a_paso_md: str,
    tiempo_objetivo_seg: int = 50,
) -> ReactivoDraft:
    claves = CLAVES_5 if examen_slug == "uam-cad" else CLAVES_4
    elegidos = distractores[: len(claves) - 1]
    pos = correcta_pos % len(claves)
    ordenados = elegidos[:pos] + [correcta] + elegidos[pos:]
    opciones = [
        OpcionReactivo(clave=clave, texto_md=texto, explicacion_md=exp)
        for clave, (texto, exp) in zip(claves, ordenados, strict=True)
    ]
    return ReactivoDraft(
        slug=slug,
        tema_slug=tema_slug,
        examen_slug=examen_slug,
        concepto_clave=concepto_clave,
        es_variacion=es_variacion,
        enunciado_md=enunciado_md,
        estimulo_tipo=estimulo_tipo,
        estimulo_contenido=estimulo_contenido,
        opciones=opciones,
        respuesta_correcta=claves[pos],
        desarrollo_paso_a_paso_md=desarrollo_paso_a_paso_md,
        tiempo_objetivo_seg=tiempo_objetivo_seg,
        sympy_spec=None,
    )


def obtener_reactivos_humanidades_ola_1() -> list[ReactivoDraft]:
    """Devuelve reactivos verificados para Arte, Percepción Espacial 3D y Filosofía."""
    return [
        # =====================================================================
        # 12. arte-clasico-y-prehispanico (UAM CAD 5 incisos + INBAL 4 incisos)
        # =====================================================================
        _crear_reactivo_conceptual(
            slug="art-cla-talud-base",
            tema_slug="arte-clasico-y-prehispanico",
            examen_slug="uam-cad",
            concepto_clave="arquitectura-talud-tablero",
            es_variacion=False,
            enunciado_md=(
                "Observa el perfil arquitectónico de la lámina: un cuerpo inclinado inferior sostiene un "
                "panel vertical enmarcado con molduras. ¿A qué sistema constructivo mesoamericano corresponde?"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_talud_tablero(),
            correcta_pos=1,
            correcta=(
                "Sistema talud-tablero característico de Teotihuacan.",
                "El talud inclinado combinado con un tablero vertical enmarcado define la arquitectura clásica teotihuacana.",
            ),
            distractores=[
                ("Bóveda falsa maya por aproximación de hiladas.", "La bóveda falsa cubre espacios interiores escalonando piedras hacia adentro, no es un perfil exterior de basamento."),
                ("Arco de medio punto romano sobre pilastras.", "El arco de medio punto pertenece a la ingeniería romana, no a los basamentos mesoamericanos."),
                ("Arbotante gótico con contrafuerte exterior.", "Los arbotantes transmiten empujes laterales en catedrales góticas europeas."),
                ("Capitel corintio con hojas de acanto.", "El orden corintio es un remate de columna grecolatina, no un sistema de basamento piramidal."),
            ],
            desarrollo_paso_a_paso_md="1. Identifica la pendiente inferior (talud) y el panel vertical rehundido superior (tablero). 2. Asócialo al horizonte Clásico teotihuacano.",
        ),
        _crear_reactivo_conceptual(
            slug="art-cla-talud-var1",
            tema_slug="arte-clasico-y-prehispanico",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="arquitectura-talud-tablero",
            es_variacion=True,
            enunciado_md=(
                "En la arquitectura ritual del periodo Clásico mesoamericano, el módulo de la lámina "
                "(cuerpo en declive coronado por un marco rectangular vertical) tuvo su foco de irradiación en:"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_talud_tablero(),
            correcta_pos=0,
            correcta=(
                "Teotihuacan, desde donde influyó a Monte Albán y el área maya.",
                "Teotihuacan consolidó el perfil talud-tablero y lo difundió por gran parte de Mesoamérica durante el Clásico.",
            ),
            distractores=[
                ("La Venta, como rasgo exclusivo del periodo Preclásico olmeca.", "La arquitectura olmeca empleó plataformas de tierra apisonada, no el perfil talud-tablero clásico."),
                ("Tula, como innovación exclusiva del Posclásico tolteca.", "Tula es posterior y destaca por columnas antropomorfas (atlantes) y salones hipóstilos."),
                ("Tenochtitlan, introducido únicamente en el siglo XV mexica.", "El sistema talud-tablero existía más de un milenio antes del auge mexica."),
            ],
            desarrollo_paso_a_paso_md="1. Reconoce el perfil talud-tablero en la lámina. 2. Ubícalo cronológicamente en el Clásico con centro difusor en Teotihuacan.",
        ),
        _crear_reactivo_conceptual(
            slug="art-cla-talud-var2",
            tema_slug="arte-clasico-y-prehispanico",
            examen_slug="uam-cad",
            concepto_clave="arquitectura-talud-tablero",
            es_variacion=True,
            enunciado_md=(
                "¿Qué función plástica y constructiva cumple la parte vertical superior del perfil "
                "mesoamericano mostrado en la lámina?"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_talud_tablero(),
            correcta_pos=3,
            correcta=(
                "Actúa como tablero enmarcado para alojar relieves escultóricos o pintura mural.",
                "El tablero crea un plano vertical sombreado que resalta relieves como las serpientes emplumadas y la policromía.",
            ),
            distractores=[
                ("Sirve como canal de desagüe para bóvedas de crucería.", "No existían bóvedas de crucería en Mesoamérica; el tablero es un paramento vertical ornamental y estructural."),
                ("Sostiene arcos ojivales en la nave central.", "Los arcos ojivales corresponden al gótico europeo, no a basamentos mesoamericanos."),
                ("Reemplaza la escalinata principal de acceso al templo.", "Las escalinatas con alfardas corren al frente y no son sustituidas por el tablero."),
                ("Funciona como capitel jónico de columnas perimetrales.", "El tablero recorre horizontalmente los cuerpos del basamento, no remata columnas."),
            ],
            desarrollo_paso_a_paso_md="1. Observa la moldura rehundida del tablero. 2. Recuerda que su plano vertical recibía relieves estucados y pintura ritual.",
        ),
        _crear_reactivo_conceptual(
            slug="art-cla-ordenes-base",
            tema_slug="arte-clasico-y-prehispanico",
            examen_slug="uam-cad",
            concepto_clave="ordenes-griegos-y-gotico",
            es_variacion=False,
            enunciado_md=(
                "¿Qué elemento estructural permitió a la arquitectura gótica abrir grandes ventanales con "
                "vitrales al trasladar el empuje de las bóvedas hacia el exterior?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=2,
            correcta=(
                "El sistema de arbotantes y contrafuertes exteriores combinado con bóveda de crucería.",
                "Al concentrar cargas en nervios y derivarlas afuera mediante arbotantes, el muro dejó de ser portante y se abrió a vitrales.",
            ),
            distractores=[
                ("El muro grueso románico sin vanos ni nervaduras.", "Los muros gruesos románicos soportaban todo el peso y limitaban el tamaño de las ventanas."),
                ("La columna dórica sin basa y arquitrabe recto.", "El sistema arquitrabado griego no emplea bóvedas ni arbotantes."),
                ("La cúpula de hormigón con óculo central.", "Es un recurso clásico romano (Panteón), no el sistema de descarga exterior gótico."),
                ("El arco falso maya por hiladas saledizas.", "El arco falso corresponde a Mesoamérica y produce espacios estrechos sin vitrales."),
            ],
            desarrollo_paso_a_paso_md="1. Relaciona vitrales amplios con descarga de peso fuera del muro. 2. Identifica bóveda de crucería + arbotantes como clave del gótico.",
        ),
        _crear_reactivo_conceptual(
            slug="art-cla-ordenes-var1",
            tema_slug="arte-clasico-y-prehispanico",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="ordenes-griegos-y-gotico",
            es_variacion=True,
            enunciado_md=(
                "En la arquitectura clásica griega, ¿qué rasgo distingue de inmediato al orden jónico "
                "frente al orden dórico?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=1,
            correcta=(
                "Su capitel decorado con dos volutas en espiral y la presencia de basa bajo el fuste.",
                "El orden jónico se reconoce por sus volutas en el capitel y por apoyar el fuste sobre una basa moldurada.",
            ),
            distractores=[
                ("La ausencia total de decoración y fuste apoyado directo al estilóbato.", "Esa descripción corresponde al orden dórico, no al jónico."),
                ("Un capitel recubierto exclusivamente por hojas de acanto.", "Las hojas de acanto definen al orden corintio."),
                ("El uso de arco apuntado y nervaduras diagonales.", "Esos rasgos pertenecen al gótico medieval, no a Grecia clásica."),
            ],
            desarrollo_paso_a_paso_md="1. Compara capiteles clásicos: dórico (liso), jónico (volutas), corintio (acanto). 2. Confirma que el jónico incluye basa.",
        ),
        _crear_reactivo_conceptual(
            slug="art-cla-ordenes-var2",
            tema_slug="arte-clasico-y-prehispanico",
            examen_slug="uam-cad",
            concepto_clave="ordenes-griegos-y-gotico",
            es_variacion=True,
            enunciado_md=(
                "¿Cuál de las siguientes parejas asocia correctamente un estilo histórico con su arco característico?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=4,
            correcta=(
                "Románico — arco de medio punto; Gótico — arco apuntado u ojival.",
                "El románico conserva el arco semicircular de medio punto, mientras el gótico adopta el arco apuntado para mayor verticalidad.",
            ),
            distractores=[
                ("Románico — arco apuntado; Gótico — arquitrabe dórico.", "Invierte el arco del gótico y atribuye un sistema griego sin arcos al gótico."),
                ("Griego clásico — arco ojival; Romano — talud-tablero.", "Grecia usó dintel arquitrabado y el talud-tablero es mesoamericano."),
                ("Gótico — arco de medio punto exclusivo; Maya — bóveda de crucería.", "El gótico usa arco apuntado y los mayas usaron bóveda falsa por aproximación."),
                ("Barroco — ausencia de arcos; Románico — arbotantes volados.", "Los arbotantes volados son góticos, no románicos."),
            ],
            desarrollo_paso_a_paso_md="1. Recuerda la secuencia: Roma y Románico usan arco de medio punto; Gótico introduce el arco apuntado.",
        ),
        # =====================================================================
        # 13. renacimiento-barroco-colonial
        # =====================================================================
        _crear_reactivo_conceptual(
            slug="art-ren-persp-base",
            tema_slug="renacimiento-barroco-colonial",
            examen_slug="uam-cad",
            concepto_clave="perspectiva-renacimiento-vs-barroco",
            es_variacion=False,
            enunciado_md=(
                "El diagrama muestra líneas ortogonales que convergen en un único punto sobre la línea de "
                "horizonte. ¿Qué conquista técnica del Renacimiento temprano representa?"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_perspectiva_renacentista(),
            correcta_pos=0,
            correcta=(
                "La perspectiva lineal cónica sistematizada en el Quattrocento por Brunelleschi y Alberti.",
                "La perspectiva de un punto de fuga permitió construir profundidad geométrica racional sobre un plano bidimensional.",
            ),
            distractores=[
                ("El tenebrismo dramático desarrollado por Caravaggio en el siglo XVII.", "El tenebrismo trabaja contrastes extremos de luz y sombra, no la fuga geométrica central."),
                ("El cubismo analítico de múltiples puntos de vista simultáneos.", "El cubismo rompió precisamente la perspectiva renacentista de un solo punto de vista."),
                ("El arte tequitqui de relieves planos en atrios novohispanos.", "El arte tequitqui se caracteriza por el sincretismo formal indígena-europeo, no por la perspectiva cónica."),
                ("La proyección isométrica donde las paralelas jamás convergen.", "En isometría las líneas paralelas se mantienen paralelas y no fugan a un punto."),
            ],
            desarrollo_paso_a_paso_md="1. Identifica la convergencia de rectas hacia un punto de fuga central. 2. Vincúlala con la sistematización geométrica del Renacimiento italiano.",
        ),
        _crear_reactivo_conceptual(
            slug="art-ren-persp-var1",
            tema_slug="renacimiento-barroco-colonial",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="perspectiva-renacimiento-vs-barroco",
            es_variacion=True,
            enunciado_md=(
                "A diferencia de la composición simétrica y serena sugerida por el esquema renacentista de la "
                "lámina, ¿qué rasgo visual define a la pintura barroca del siglo XVII?"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_perspectiva_renacentista(),
            correcta_pos=2,
            correcta=(
                "Composiciones abiertas en diagonal, dinamismo teatral y claroscuro intenso.",
                "El Barroco sustituyó el equilibrio cerrado renacentista por tensión diagonal, movimiento y contrastes dramáticos de luz.",
            ),
            distractores=[
                ("Hieratismo frontal sin volumen propio del arte egipcio.", "El Barroco busca justamente movimiento y corporeidad, lo opuesto a la rigidez frontal."),
                ("Eliminación total de la figura humana en favor de retículas ortogonales.", "Eso describe al neoplasticismo del siglo XX, no al Barroco."),
                ("Uso exclusivo de fondos dorados planos sin profundidad espacial.", "Los fondos dorados planos pertenecen a la tradición bizantina y gótica temprana."),
            ],
            desarrollo_paso_a_paso_md="1. Contrasta Renacimiento (simetría, calma, claridad) contra Barroco (diagonales, dramatismo, claroscuro).",
        ),
        _crear_reactivo_conceptual(
            slug="art-ren-persp-var2",
            tema_slug="renacimiento-barroco-colonial",
            examen_slug="uam-cad",
            concepto_clave="perspectiva-renacimiento-vs-barroco",
            es_variacion=True,
            enunciado_md=(
                "En el esquema de perspectiva lineal de la lámina, ¿qué representa la línea horizontal punteada "
                "sobre la cual se ubica el punto de fuga?"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_perspectiva_renacentista(),
            correcta_pos=1,
            correcta=(
                "La línea de horizonte, que corresponde exactamente a la altura de los ojos del observador.",
                "En perspectiva cónica, la línea de horizonte fija el nivel visual del espectador y contiene los puntos de fuga horizontales.",
            ),
            distractores=[
                ("La línea de tierra donde descansan todas las sombras arrojadas.", "La línea de tierra marca el plano base del suelo, no la altura visual donde fuga el horizonte."),
                ("El eje de simetría vertical que divide el cuadro en mitades.", "La línea punteada es horizontal, no vertical."),
                ("El borde superior del plano de proyección isométrica.", "La perspectiva cónica no es proyección isométrica."),
                ("Una línea auxiliar que solo existe en pinturas de paisaje marino.", "Toda escena en perspectiva lineal posee línea de horizonte, incluso en interiores arquitectónicos."),
            ],
            desarrollo_paso_a_paso_md="1. Ubica la recta punteada que pasa por el punto de fuga. 2. Identifícala como la línea de horizonte o altura del ojo.",
        ),
        _crear_reactivo_conceptual(
            slug="art-ren-novo-base",
            tema_slug="renacimiento-barroco-colonial",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="barroco-novohispano-estipite",
            es_variacion=False,
            enunciado_md=(
                "¿Qué elemento vertical en forma de pirámide truncada invertida, compuesto por cuerpos "
                "geométricos superpuestos, caracteriza al barroco churrigueresco novohispano del siglo XVIII?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=3,
            correcta=(
                "La pilastra estípite.",
                "El estípite sustituyó a la columna salomónica en retablos y portadas churriguerescas del siglo XVIII en la Nueva España.",
            ),
            distractores=[
                ("La columna salomónica de fuste helicoidal.", "La columna salomónica tiene fuste torcido en espiral y dominó la etapa barroca previa del siglo XVII."),
                ("El capitel dórico griego.", "Pertenece al mundo clásico grecolatino y a su recuperación neoclásica, no al churrigueresco."),
                ("El arbotante ojival gótico.", "Corresponde a la ingeniería medieval europea, no a los retablos novohispanos."),
            ],
            desarrollo_paso_a_paso_md="1. Recuerda la forma de pirámide truncada invertida con cubos y molduras. 2. Asóciala directamente con el estípite churrigueresco.",
        ),
        _crear_reactivo_conceptual(
            slug="art-ren-novo-var1",
            tema_slug="renacimiento-barroco-colonial",
            examen_slug="uam-cad",
            concepto_clave="barroco-novohispano-estipite",
            es_variacion=True,
            enunciado_md=(
                "En la historia del arte en México, el término 'arte tequitqui' del siglo XVI designa:"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=0,
            correcta=(
                "La producción plástica cristiana ejecutada por manos indígenas que incorporó rasgos formales y simbólicos prehispánicos.",
                "Acuñado por José Moreno Villa, 'tequitqui' describe el sincretismo visual en cruces atriales, portadas y murales conventuales del siglo XVI.",
            ),
            distractores=[
                ("El estilo neoclásico impulsado por la Academia de San Carlos.", "El neoclásico llegó a finales del siglo XVIII buscando rigor académico europeo, no sincretismo del siglo XVI."),
                ("La pintura de vanguardia abstracta posterior a 1950.", "Corresponde a la Generación de la Ruptura en el siglo XX."),
                ("La arquitectura exclusivamente civil del Porfiriato.", "El Porfiriato adoptó el eclecticismo y el art nouveau europeos en el cambio de siglo XIX-XX."),
                ("El barroco de columnas salomónicas exclusivo de España.", "El tequitqui es específico del encuentro cultural novohispano del siglo XVI."),
            ],
            desarrollo_paso_a_paso_md="1. Vincula 'tequitqui' (tributario en náhuatl) con la obra de artesanos indígenas en conventos del siglo XVI.",
        ),
        _crear_reactivo_conceptual(
            slug="art-ren-novo-var2",
            tema_slug="renacimiento-barroco-colonial",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="barroco-novohispano-estipite",
            es_variacion=True,
            enunciado_md=(
                "¿Qué diferencia principal existe entre la columna salomónica y el estípite dentro del "
                "barroco novohispano?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=1,
            correcta=(
                "La salomónica posee fuste helicoidal en espiral, mientras el estípite es una pilastra geométrica de pirámide invertida.",
                "Esa distinción formal permite fechar retablos y portadas entre el barroco salomónico (s. XVII) y el churrigueresco (s. XVIII).",
            ),
            distractores=[
                ("La salomónica es propia del Neoclásico y el estípite del Románico.", "Ambos son recursos del Barroco, no del Neoclásico ni del Románico."),
                ("El estípite carece de ornamento y la salomónica solo se usa en exteriores.", "El estípite es altamente ornamentado y la salomónica aparece tanto en portadas como en retablos interiores."),
                ("Ambos términos son sinónimos para describir arcos apuntados.", "Ninguno de los dos es un arco; son soportes verticales ornamentales."),
            ],
            desarrollo_paso_a_paso_md="1. Visualiza el fuste en espiral (salomónica) frente a la pilastra troncopiramidal invertida (estípite).",
        ),
        # =====================================================================
        # 14. arte-moderno-contemporaneo
        # =====================================================================
        _crear_reactivo_conceptual(
            slug="art-mod-vang-base",
            tema_slug="arte-moderno-contemporaneo",
            examen_slug="uam-cad",
            concepto_clave="vanguardias-abstraccion-geometrica",
            es_variacion=False,
            enunciado_md=(
                "Observa la composición de la lámina: retícula estricta de líneas negras ortogonales y "
                "planos rectangulares puros. ¿A qué vanguardia histórica del siglo XX remite?"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_abstraccion_geometrica(),
            correcta_pos=2,
            correcta=(
                "Neoplasticismo (De Stijl), encabezado por Piet Mondrian.",
                "El neoplasticismo depuró la pintura a horizontales, verticales, colores primarios y no-colores para alcanzar equilibrio universal.",
            ),
            distractores=[
                ("Impresionismo al aire libre centrado en la pincelada atmosférica.", "El impresionismo captura luz cambiante con pinceladas sueltas, sin retículas geométricas abstractas."),
                ("Surrealismo onírico de asociaciones figurativas irracionales.", "El surrealismo explora sueños e inconsciente, no abstracción ortogonal estricta."),
                ("Expresionismo gestual de trazos violentos y diagonales.", "El expresionismo prioriza el gesto emocional y la distorsión, opuesto al orden ortogonal de De Stijl."),
                ("Barroco tenebrista basado en claroscuro teatral.", "El barroco es figurativo y dramático del siglo XVII, no una vanguardia abstracta."),
            ],
            desarrollo_paso_a_paso_md="1. Identifica ángulos rectos, líneas ortogonales y planos puros. 2. Relaciónalo con Mondrian y el movimiento De Stijl (neoplasticismo).",
        ),
        _crear_reactivo_conceptual(
            slug="art-mod-vang-var1",
            tema_slug="arte-moderno-contemporaneo",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="vanguardias-abstraccion-geometrica",
            es_variacion=True,
            enunciado_md=(
                "¿Qué vanguardia de inicios del siglo XX introdujo el 'ready-made' para cuestionar la idea "
                "tradicional de obra de arte basada en la destreza manual?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=0,
            correcta=(
                "El dadaísmo, mediante piezas como 'La fuente' de Marcel Duchamp.",
                "Duchamp desplazó el valor artístico de la manufactura hacia la selección conceptual y el contexto institucional.",
            ),
            distractores=[
                ("El impresionismo, con los estudios de luz de Claude Monet.", "El impresionismo renovó el color y la pincelada dentro de la pintura de caballete, sin ready-mades."),
                ("El neoclasicismo, con el retorno a modelos grecorromanos.", "El neoclasicismo defendía justamente el oficio académico clásico."),
                ("El muralismo mexicano, con narrativas épicas al fresco.", "El muralismo privilegió la pintura monumental pública con mensaje histórico y social."),
            ],
            desarrollo_paso_a_paso_md="1. Asocia 'ready-made' con objeto cotidiano descontextualizado. 2. Identifica a Marcel Duchamp y el movimiento dadaísta.",
        ),
        _crear_reactivo_conceptual(
            slug="art-mod-vang-var2",
            tema_slug="arte-moderno-contemporaneo",
            examen_slug="uam-cad",
            concepto_clave="vanguardias-abstraccion-geometrica",
            es_variacion=True,
            enunciado_md=(
                "A diferencia de la abstracción puramente ortogonal de la lámina, ¿qué innovación aportó "
                "el cubismo analítico de Picasso y Braque?"
            ),
            estimulo_tipo="imagen_curada",
            estimulo_contenido=svg_abstraccion_geometrica(),
            correcta_pos=4,
            correcta=(
                "La fragmentación del objeto en facetas que integran múltiples puntos de vista simultáneos.",
                "El cubismo abandonó la perspectiva única renacentista para mostrar varias caras del volumen en un mismo plano.",
            ),
            distractores=[
                ("El regreso estricto a la perspectiva de un solo punto de fuga.", "El cubismo rompió deliberadamente la perspectiva lineal tradicional."),
                ("La copia fotográfica hiperrealista de la naturaleza.", "El cubismo descompone geométricamente las formas en lugar de imitar la fotografía."),
                ("El uso exclusivo de colores primarios sin ninguna referencia a objetos.", "Esa reducción absoluta pertenece al neoplasticismo, no al cubismo analítico."),
                ("La pintura mural al fresco sobre edificios barrocos.", "El cubismo analítico surgió en pintura de caballete en París hacia 1907-1912."),
            ],
            desarrollo_paso_a_paso_md="1. Recuerda el principio cubista: descomponer la figura en planos y mostrar varios ángulos a la vez.",
        ),
        _crear_reactivo_conceptual(
            slug="art-mod-semi-base",
            tema_slug="arte-moderno-contemporaneo",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="semiotica-peirce-signos",
            es_variacion=False,
            enunciado_md=(
                "Según la clasificación semiótica de Charles S. Peirce, una huella de zapato impresa en el "
                "lodo húmedo funciona primordialmente como:"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=1,
            correcta=(
                "Índice, porque mantiene una relación física causal y de contigüidad con el pie que la produjo.",
                "El índice señala su objeto por conexión real o causal (como humo respecto al fuego o una huella respecto al paso).",
            ),
            distractores=[
                ("Símbolo, porque depende exclusivamente de una regla lingüística arbitraria.", "La huella no requiere convención cultural para indicar que alguien pisó ahí."),
                ("Metáfora pura sin vínculo físico con su referente.", "Una metáfora opera por sustitución poética, no por rastro causal material."),
                ("Alegoría barroca de carácter literario.", "No pertenece a la tríada semiótica de Peirce (ícono, índice, símbolo)."),
            ],
            desarrollo_paso_a_paso_md="1. Evalúa el vínculo signo-referente: semejanza = ícono, causa física = índice, convención = símbolo. 2. La huella es causa física -> índice.",
        ),
        _crear_reactivo_conceptual(
            slug="art-mod-semi-var1",
            tema_slug="arte-moderno-contemporaneo",
            examen_slug="uam-cad",
            concepto_clave="semiotica-peirce-signos",
            es_variacion=True,
            enunciado_md=(
                "En diseño de señalética, un pictograma que representa un teléfono mediante su silueta "
                "reconocible opera principalmente como:"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=0,
            correcta=(
                "Ícono, pues se relaciona con el objeto por semejanza visual directa.",
                "El ícono reproduce rasgos visuales o estructurales del referente para ser reconocido sin necesidad de texto.",
            ),
            distractores=[
                ("Índice, porque el dibujo fue causado físicamente por un teléfono real.", "El pictograma es una representación gráfica por parecido, no una huella física."),
                ("Símbolo puro, completamente arbitrario y sin parecido alguno.", "Aunque el diseño se estiliza, su lectura parte de la semejanza formal con el auricular."),
                ("Sintagma verbal propio de la gramática escrita.", "Un pictograma es un signo visual, no una cadena verbal."),
                ("Rastro químico o síntoma fisiológico.", "Eso corresponde a índices naturales, no a pictogramas de diseño."),
            ],
            desarrollo_paso_a_paso_md="1. Identifica que la relación entre pictograma y objeto se basa en semejanza visual. 2. En Peirce, semejanza = ícono.",
        ),
        _crear_reactivo_conceptual(
            slug="art-mod-semi-var2",
            tema_slug="arte-moderno-contemporaneo",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="semiotica-peirce-signos",
            es_variacion=True,
            enunciado_md=(
                "¿Cuál de los siguientes ejemplos corresponde mejor a un 'símbolo' en la semiótica de Peirce?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=3,
            correcta=(
                "La palabra escrita 'AGUA' o una bandera nacional, cuyo significado depende de una convención cultural.",
                "El símbolo une significante y significado mediante una regla o acuerdo social aprendido, sin parecido físico obligatorio.",
            ),
            distractores=[
                ("El humo que sale de una chimenea encendida.", "El humo es un índice por relación física causal con el fuego."),
                ("Una fotografía realista de un edificio.", "La fotografía combina índice luminoso e ícono por semejanza, no es convención arbitraria."),
                ("Un mapa a escala que conserva las proporciones del terreno.", "Un mapa funciona como ícono diagramático por correspondencia estructural."),
            ],
            desarrollo_paso_a_paso_md="1. Busca el caso donde no haya ni semejanza directa ni causalidad física, sino acuerdo social. 2. Las palabras y banderas son símbolos.",
        ),
        # =====================================================================
        # 16. perspectiva-vistas-volumen (UAM CAD — 5 incisos + SVG 3D!)
        # =====================================================================
        _crear_reactivo_conceptual(
            slug="dib-vol-iso-base",
            tema_slug="perspectiva-vistas-volumen",
            examen_slug="uam-cad",
            concepto_clave="percepcion-espacial-isometria-3d",
            es_variacion=False,
            enunciado_md=(
                "Observa el sólido escalonado en proyección isométrica. Si lo miras estrictamente desde arriba "
                "(planta superior), ¿qué característica geométrica debes ver en el dibujo ortogonal?"
            ),
            estimulo_tipo="svg",
            estimulo_contenido=svg_solido_isometrico_escalonado(3, 1),
            correcta_pos=1,
            correcta=(
                "El contorno rectangular de la base con el rectángulo del bloque superior proyectado en su interior.",
                "En planta se proyectan los bordes visibles de ambos niveles de altura sin distorsión de perspectiva.",
            ),
            distractores=[
                ("Un único rectángulo liso sin ninguna línea interior.", "Omitiría las aristas visibles del escalón superior que cambia de nivel."),
                ("Un triángulo con líneas convergentes hacia un punto de fuga.", "La proyección ortogonal no converge en punto de fuga ni altera la forma rectangular de las caras."),
                ("Dos figuras completamente separadas sin tocarse.", "El bloque superior descansa sobre la base, por lo que queda contenido dentro de su perímetro."),
                ("Un círculo inscrito en el centro de la base.", "El sólido está formado exclusivamente por caras planas ortogonales, sin cilindros."),
            ],
            desarrollo_paso_a_paso_md="1. Proyecta verticalmente cada cara horizontal del sólido hacia abajo. 2. Obtienes el perímetro de la base con el rectángulo del escalón superior dentro.",
        ),
        _crear_reactivo_conceptual(
            slug="dib-vol-iso-var1",
            tema_slug="perspectiva-vistas-volumen",
            examen_slug="uam-cad",
            concepto_clave="percepcion-espacial-isometria-3d",
            es_variacion=True,
            enunciado_md=(
                "En la proyección isométrica del sólido mostrado, ¿qué ángulo forman entre sí los tres ejes "
                "principales de ancho, profundidad y altura sobre el plano del dibujo?"
            ),
            estimulo_tipo="svg",
            estimulo_contenido=svg_solido_isometrico_escalonado(3, 1),
            correcta_pos=0,
            correcta=(
                "120° entre cada par de ejes (ejes horizontales inclinados a 30° respecto a la horizontal).",
                "Por definición, en isometría los tres ejes se reparten equitativamente los 360° en tres ángulos iguales de 120°.",
            ),
            distractores=[
                ("90° entre todos los ejes sobre el papel.", "Es imposible dibujar tres ejes mutuamente a 90° en un plano bidimensional."),
                ("45° entre altura y profundidad y 180° en la base.", "Esos ángulos no corresponden a la simetría igual de la proyección isométrica."),
                ("60° entre los tres ejes convergiendo en un punto de fuga.", "La isometría es axonométrica paralela, no cónica con punto de fuga."),
                ("150° entre los ejes horizontales y 60° con la vertical.", "Eso produciría una proyección asimétrica distinta a la isometría."),
            ],
            desarrollo_paso_a_paso_md="1. Divide 360° en 3 partes iguales: 120° entre ejes. 2. Verifica que 120° - 90° = 30° de inclinación respecto a la horizontal.",
        ),
        _crear_reactivo_conceptual(
            slug="dib-vol-iso-var2",
            tema_slug="perspectiva-vistas-volumen",
            examen_slug="uam-cad",
            concepto_clave="percepcion-espacial-isometria-3d",
            es_variacion=True,
            enunciado_md=(
                "¿Qué sucede con dos aristas paralelas del sólido isométrico de la figura al prolongarlas "
                "indefinidamente en el dibujo?"
            ),
            estimulo_tipo="svg",
            estimulo_contenido=svg_solido_isometrico_escalonado(3, 1),
            correcta_pos=3,
            correcta=(
                "Permanecen estrictamente paralelas y nunca se cruzan.",
                "La proyección isométrica es una proyección paralela cilíndrica; conserva el paralelismo sin puntos de fuga.",
            ),
            distractores=[
                ("Convergen en un único punto de fuga sobre la línea de horizonte.", "Eso ocurre en perspectiva cónica de un punto, no en isometría."),
                ("Convergen en dos puntos de fuga laterales.", "Eso describe la perspectiva cónica oblicua de dos puntos."),
                ("Se curvan siguiendo arcos de circunferencia.", "Las rectas proyectadas en sistemas lineales siguen siendo rectas."),
                ("Se vuelven perpendiculares al alcanzar el borde de la lámina.", "Dos rectas paralelas jamás cambian su ángulo relativo al prolongarse."),
            ],
            desarrollo_paso_a_paso_md="1. Distingue proyección paralela (isométrica) de perspectiva cónica. 2. En isometría las aristas paralelas nunca convergen.",
        ),
        _crear_reactivo_conceptual(
            slug="dib-vol-ort-base",
            tema_slug="perspectiva-vistas-volumen",
            examen_slug="uam-cad",
            concepto_clave="vistas-ortogonales-alzado-planta-perfil",
            es_variacion=False,
            enunciado_md=(
                "Analiza las tres vistas ortogonales de la figura (Alzado en L, Perfil con división horizontal y "
                "Planta con división vertical). ¿Qué sólido tridimensional describen?"
            ),
            estimulo_tipo="svg",
            estimulo_contenido=svg_vistas_ortogonales_prisma(),
            correcta_pos=2,
            correcta=(
                "Un prisma recto en forma de L (escalón único a todo lo ancho de su profundidad).",
                "El alzado define el perfil en L, mientras que la línea horizontal del perfil y la vertical de la planta marcan el escalón recto.",
            ),
            distractores=[
                ("Una pirámide cuadrangular centrada sobre la base.", "Una pirámide tendría contornos triangulares en alzado y perfil, con diagonales en planta."),
                ("Un cilindro hueco acostado sobre el plano horizontal.", "Un cilindro mostraría un círculo en una de las vistas principales."),
                ("Un cubo macizo sin ningún recorte ni escalón.", "Un cubo macizo tendría tres cuadrados lisos sin líneas divisorias internas."),
                ("Dos prismas desconectados flotando en planos distintos.", "Las tres vistas muestran un volumen continuo de base unificada."),
            ],
            desarrollo_paso_a_paso_md="1. Lee el contorno en L del alzado. 2. Comprueba que el escalón coincide con la línea horizontal del perfil y la vertical de la planta.",
        ),
        _crear_reactivo_conceptual(
            slug="dib-vol-ort-var1",
            tema_slug="perspectiva-vistas-volumen",
            examen_slug="uam-cad",
            concepto_clave="vistas-ortogonales-alzado-planta-perfil",
            es_variacion=True,
            enunciado_md=(
                "En el juego de vistas ortogonales mostrado, ¿qué dimensión comparten exactamente el Alzado "
                "y la Planta?"
            ),
            estimulo_tipo="svg",
            estimulo_contenido=svg_vistas_ortogonales_prisma(),
            correcta_pos=4,
            correcta=(
                "El ancho total del objeto.",
                "El alzado muestra ancho × alto y la planta muestra ancho × profundidad, por lo que comparten el ancho.",
            ),
            distractores=[
                ("La altura total del objeto.", "La altura se ve en alzado y perfil, pero no en la vista superior (planta)."),
                ("La profundidad exclusivamente.", "La profundidad aparece en planta y perfil, no en el alzado frontal."),
                ("El volumen en centímetros cúbicos sin dimensiones lineales.", "Cada vista bidimensional proyecta dos dimensiones lineales, no el volumen directo."),
                ("Ninguna dimensión, pues cada vista usa una escala independiente.", "Todas las vistas ortogonales de un mismo juego deben conservar la misma escala y alineación."),
            ],
            desarrollo_paso_a_paso_md="1. Alzado = ancho × alto; Planta = ancho × profundidad. 2. La dimensión común es el ancho.",
        ),
        _crear_reactivo_conceptual(
            slug="dib-vol-ort-var2",
            tema_slug="perspectiva-vistas-volumen",
            examen_slug="uam-cad",
            concepto_clave="vistas-ortogonales-alzado-planta-perfil",
            es_variacion=True,
            enunciado_md=(
                "En las vistas ortogonales de la lámina, ¿qué representa la línea horizontal continua "
                "dibujada a media altura dentro del Perfil lateral?"
            ),
            estimulo_tipo="svg",
            estimulo_contenido=svg_vistas_ortogonales_prisma(),
            correcta_pos=1,
            correcta=(
                "La arista visible donde termina el escalón horizontal del prisma en L.",
                "Al ver el sólido de lado, el cambio de plano entre la cara horizontal del escalón y la pared vertical se proyecta como una línea horizontal.",
            ),
            distractores=[
                ("Un eje de simetría de una perforación circular.", "Los ejes de simetría se dibujan con línea de trazo y punto, no continua gruesa."),
                ("Una arista oculta detrás de la cara posterior.", "Las aristas ocultas se representan con línea segmentada (discontinua), no continua."),
                ("La línea de horizonte de una perspectiva cónica.", "En proyección ortogonal no existe línea de horizonte."),
                ("Un error de dibujo que sobra en la vista lateral.", "La línea es indispensable para mantener correspondencia exacta con el escalón del alzado."),
            ],
            desarrollo_paso_a_paso_md="1. Proyecta horizontalmente el vértice interior de la L del alzado hacia el perfil. 2. Verás que coincide exactamente con la línea continua.",
        ),
        # =====================================================================
        # 17. logica-y-argumentacion (UNAM Área 4 — 4 incisos)
        # =====================================================================
        _crear_reactivo_conceptual(
            slug="fil-log-fal-base",
            tema_slug="logica-y-argumentacion",
            examen_slug="unam-area-4",
            concepto_clave="identificacion-falacias-informales",
            es_variacion=False,
            enunciado_md=(
                "Lee el argumento: 'El plan de movilidad urbana propuesto por Sofía debe ser rechazado "
                "porque ella nunca ha manejado un automóvil'. ¿Qué falacia informal se comete?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=0,
            correcta=(
                "Falacia ad hominem (ataque a la persona o circunstancia en vez de evaluar el argumento).",
                "Se descalifica la propuesta atacando una condición personal de Sofía en lugar de analizar sus datos o viabilidad.",
            ),
            distractores=[
                ("Falacia ad populum (apelar a la opinión mayoritaria).", "El enunciado no invoca lo que opina la mayoría de la gente."),
                ("Falso dilema (reducir a dos opciones extremas).", "No presenta una disyunción falsa del tipo 'o A o B'."),
                ("Falacia ad baculum (amenaza o coerción).", "No recurre a amenazas ni fuerza para imponer la conclusión."),
            ],
            desarrollo_paso_a_paso_md="1. Identifica el blanco de la crítica: la persona de Sofía y no el contenido del plan. 2. Clasifícalo como ad hominem.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-log-fal-var1",
            tema_slug="logica-y-argumentacion",
            examen_slug="unam-area-4",
            concepto_clave="identificacion-falacias-informales",
            es_variacion=True,
            enunciado_md=(
                "Identifica la falacia en: 'Esta marca de suplementos debe ser científicamente eficaz porque "
                "millones de personas la compran cada mes'."
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=2,
            correcta=(
                "Falacia ad populum (apelar a la popularidad o a la mayoría como prueba de verdad).",
                "Que muchas personas compren un producto no demuestra su eficacia científica; apela al consenso popular.",
            ),
            distractores=[
                ("Falacia ad hominem (descalificación personal).", "No ataca el carácter de ningún interlocutor."),
                ("Falacia de petición de principio (circularidad).", "No repite la conclusión como premisa, sino que invoca la cantidad de compradores."),
                ("Falacia ad ignorantiam (apelar a falta de pruebas).", "No dice que sea eficaz porque nadie probó lo contrario."),
            ],
            desarrollo_paso_a_paso_md="1. Observa que la premisa usa la popularidad ('millones de personas') para probar verdad. 2. Corresponde a ad populum.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-log-fal-var2",
            tema_slug="logica-y-argumentacion",
            examen_slug="unam-area-4",
            concepto_clave="identificacion-falacias-informales",
            es_variacion=True,
            enunciado_md=(
                "¿Qué falacia se presenta en: 'O apruebas de inmediato este presupuesto sin cambios, o "
                "demuestras que quieres destruir la escuela'?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=1,
            correcta=(
                "Falso dilema (falsa dicotomía), al omitir alternativas intermedias legítimas.",
                "Presenta solo dos extremos excluyentes ignorando opciones como revisar, enmendar o negociar el presupuesto.",
            ),
            distractores=[
                ("Falacia ad verecundiam (autoridad impropia).", "No cita a ningún experto o figura de autoridad externa."),
                ("Falacia de composición (atribuir parte al todo).", "No transfiere propiedades de los componentes a un conjunto."),
                ("Falacia post hoc (falsa causalidad temporal).", "No concluye causalidad a partir de una sucesión temporal."),
            ],
            desarrollo_paso_a_paso_md="1. Detecta la estructura rígida 'O A o B' cuando existen opciones intermedias. 2. Clasifícala como falso dilema.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-log-reg-base",
            tema_slug="logica-y-argumentacion",
            examen_slug="unam-area-4",
            concepto_clave="validez-modus-ponens-tollens",
            es_variacion=False,
            enunciado_md=(
                "Dadas las premisas: 'Si llueve, la calle se moja' ($P \\to Q$) y 'La calle no está mojada' "
                "($\\neg Q$), ¿qué conclusión es deductivamente válida por Modus Tollens?"
            ),
            estimulo_tipo="latex",
            estimulo_contenido=r"(P \to Q) \land \neg Q \vdash \,?",
            correcta_pos=3,
            correcta=(
                "No llovió ($\\neg P$).",
                "Al negar el consecuente ($\\neg Q$) en una implicación válida, se deduce necesariamente la negación del antecedente ($\\neg P$).",
            ),
            distractores=[
                ("Llovió ($P$).", "Contradice directamente la implicación dada porque $P$ obligaría a que $Q$ fuera verdadera."),
                ("La calle se mojará mañana ($Q$).", "El argumento no introduce premisas sobre el futuro y contradice $\\neg Q$."),
                ("No puede concluirse nada sobre la lluvia.", "Sí existe conclusión necesaria: el Modus Tollens es una regla deductiva válida."),
            ],
            desarrollo_paso_a_paso_md="1. Aplica Modus Tollens: de $P \\to Q$ y $\\neg Q$ se sigue necesariamente $\\neg P$ (no llovió).",
        ),
        _crear_reactivo_conceptual(
            slug="fil-log-reg-var1",
            tema_slug="logica-y-argumentacion",
            examen_slug="unam-area-4",
            concepto_clave="validez-modus-ponens-tollens",
            es_variacion=True,
            enunciado_md=(
                "Si aceptamos las premisas 'Si un metal se calienta, se dilata' ($P \\to Q$) y 'Esta barra "
                "de cobre se calentó' ($P$), ¿qué regla de inferencia valida concluir 'La barra se dilató' ($Q$)?"
            ),
            estimulo_tipo="latex",
            estimulo_contenido=r"(P \to Q) \land P \vdash Q",
            correcta_pos=0,
            correcta=(
                "Modus Ponens (afirmación del antecedente).",
                "El Modus Ponens permite desprender el consecuente $Q$ cuando se afirma el condicional $P \\to Q$ y su antecedente $P$.",
            ),
            distractores=[
                ("Modus Tollens (negación del consecuente).", "El Modus Tollens requiere negar $Q$ para concluir $\\neg P$, no afirmar $P$."),
                ("Falacia de afirmación del consecuente.", "Aquí se afirmó el antecedente $P$, lo cual sí es lógicamente válido."),
                ("Silogismo disyuntivo.", "El silogismo disyuntivo opera sobre una disyunción ($P \\lor Q$), no sobre un condicional simple."),
            ],
            desarrollo_paso_a_paso_md="1. Observa la forma $(P \\to Q) \\land P \\vdash Q$. 2. Esa regla clásica de inferencia es el Modus Ponens.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-log-reg-var2",
            tema_slug="logica-y-argumentacion",
            examen_slug="unam-area-4",
            concepto_clave="validez-modus-ponens-tollens",
            es_variacion=True,
            enunciado_md=(
                "¿Por qué es formalmente inválido concluir 'Llovió' ($P$) a partir de 'Si llueve, el patio "
                "se moja' ($P \\to Q$) y 'El patio está mojado' ($Q$)?"
            ),
            estimulo_tipo="latex",
            estimulo_contenido=r"(P \to Q) \land Q \nvdash P",
            correcta_pos=2,
            correcta=(
                "Porque incurre en la falacia formal de afirmación del consecuente: el patio pudo mojarse por otra causa.",
                "Afirmar $Q$ no garantiza $P$, ya que un condicional no excluye otras causas suficientes de $Q$ (como regar con manguera).",
            ),
            distractores=[
                ("Porque la premisa 'si llueve, el patio se moja' es falsa en la realidad.", "La invalidez aquí es formal (de estructura), no depende de la verdad empírica de la premisa."),
                ("Porque aplica incorrectamente una falacia ad hominem.", "No hay ataque personal alguno; se trata de una falacia formal proposicional."),
                ("Porque en realidad el argumento sí es válido por Modus Ponens.", "El Modus Ponens exige afirmar $P$ para concluir $Q$, no al revés."),
            ],
            desarrollo_paso_a_paso_md="1. Comprueba el contraejemplo: $P$ falso (no llovió) y $Q$ verdadero (regaron el patio) hacen verdaderas las premisas y falsa la conclusión.",
        ),
        # =====================================================================
        # 18. estetica-y-etica (UNAM Área 4 — 4 incisos)
        # =====================================================================
        _crear_reactivo_conceptual(
            slug="fil-eti-cor-base",
            tema_slug="estetica-y-etica",
            examen_slug="unam-area-4",
            concepto_clave="etica-deontologica-vs-utilitarismo",
            es_variacion=False,
            enunciado_md=(
                "Una persona decide decir la verdad únicamente porque considera que mentir no puede convertirse "
                "en ley universal, sin importar si las consecuencias le perjudican. ¿A qué ética corresponde?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=1,
            correcta=(
                "Ética deontológica kantiana (imperativo categórico y deber por el deber).",
                "Kant funda la moralidad en la buena voluntad y en máximas universalizables, no en las consecuencias del acto.",
            ),
            distractores=[
                ("Utilitarismo consecuencialista de John Stuart Mill.", "El utilitarismo evalúa el acto por la utilidad o bienestar resultante de sus consecuencias."),
                ("Hedonismo epicúreo centrado en el placer sensible.", "El hedonismo prioriza la búsqueda de placer y ausencia de dolor, no el deber universalizable."),
                ("Relativismo moral sofista.", "El relativismo niega normas morales universales, lo opuesto al imperativo categórico."),
            ],
            desarrollo_paso_a_paso_md="1. Identifica las claves: 'ley universal' y 'sin importar consecuencias'. 2. Corresponde a la ética deontológica de Kant.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-eti-cor-var1",
            tema_slug="estetica-y-etica",
            examen_slug="unam-area-4",
            concepto_clave="etica-deontologica-vs-utilitarismo",
            es_variacion=True,
            enunciado_md=(
                "¿Qué criterio emplea el utilitarismo clásico de Bentham y Mill para determinar si una acción "
                "es moralmente correcta?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=3,
            correcta=(
                "Que sus consecuencias produzcan el mayor bienestar posible para el mayor número de personas.",
                "El principio de utilidad evalúa las acciones por sus resultados agregados en felicidad y reducción del sufrimiento.",
            ),
            distractores=[
                ("Que obedezca un mandato categórico sin evaluar resultado alguno.", "Esa postura describe el deontologismo kantiano, no el utilitarismo."),
                ("Que imite las ideas eternas del mundo inteligible platónico.", "Corresponde al idealismo platónico, no al utilitarismo moderno."),
                ("Que surja únicamente de la intuición estética del agente.", "El utilitarismo se basa en consecuencias verificables de bienestar, no en gusto estético."),
            ],
            desarrollo_paso_a_paso_md="1. Recuerda que el utilitarismo es consecuencialista: mide el bienestar neto para el mayor número.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-eti-cor-var2",
            tema_slug="estetica-y-etica",
            examen_slug="unam-area-4",
            concepto_clave="etica-deontologica-vs-utilitarismo",
            es_variacion=True,
            enunciado_md=(
                "En la ética nicomáquea de Aristóteles, la virtud ética (como la valentía o la templanza) "
                "se define como:"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=0,
            correcta=(
                "Un hábito elegido que consiste en el justo medio entre un exceso y un defecto.",
                "Para Aristóteles, la virtud se forma por práctica constante y evita ambos extremos viciosos guiada por la prudencia.",
            ),
            distractores=[
                ("El cálculo matemático de placeres futuros.", "Ese cálculo hedonista corresponde a Bentham, no a Aristóteles."),
                ("La obediencia ciega a reglas sin deliberación prudencial.", "Aristóteles destaca el papel de la phrónesis (prudencia) en cada situación concreta."),
                ("La renuncia total a la vida en comunidad política.", "Para Aristóteles el ser humano es un animal político cuya plenitud ocurre en la polis."),
            ],
            desarrollo_paso_a_paso_md="1. Asocia ética de la virtud aristotélica con hábito, eudaimonía y doctrina del justo medio.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-eti-epi-base",
            tema_slug="estetica-y-etica",
            examen_slug="unam-area-4",
            concepto_clave="epistemologia-racionalismo-empirismo",
            es_variacion=False,
            enunciado_md=(
                "¿Qué corriente epistemológica sostiene que la mente nace como una 'tabula rasa' y que todo "
                "conocimiento deriva en última instancia de la experiencia sensible?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=2,
            correcta=(
                "El empirismo (John Locke y David Hume).",
                "El empirismo rechaza las ideas innatas y afirma que impresiones y sensaciones son la fuente del conocimiento.",
            ),
            distractores=[
                ("El racionalismo cartesiano.", "Descartes defendió las ideas innatas y la razón pura como fundamento seguro del saber."),
                ("El idealismo absoluto hegeliano.", "Hegel concibe el saber como despliegue dialéctico del Espíritu, no como tabula rasa sensorial."),
                ("El escepticismo pirrónico.", "El escepticismo suspende el juicio sobre la posibilidad misma de conocer con certeza."),
            ],
            desarrollo_paso_a_paso_md="1. Identifica 'tabula rasa' y primacía de los sentidos. 2. Corresponde al empirismo británico de Locke y Hume.",
        ),
        _crear_reactivo_conceptual(
            slug="fil-eti-epi-var1",
            tema_slug="estetica-y-etica",
            examen_slug="unam-area-4",
            concepto_clave="epistemologia-racionalismo-empirismo",
            es_variacion=True,
            enunciado_md=(
                "¿Cómo sintetizó Immanuel Kant el debate entre racionalismo y empirismo en su criticismo?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=1,
            correcta=(
                "Afirmó que la experiencia aporta el contenido sensible, mientras el sujeto aporta las formas y categorías a priori.",
                "Para Kant, el conocimiento requiere ambos elementos: sin sensibilidad ningún objeto nos sería dado, y sin entendimiento ninguno sería pensado.",
            ),
            distractores=[
                ("Rechazó toda intervención de los sentidos en la ciencia física.", "Kant sostuvo que sin datos empíricos los conceptos quedan vacíos."),
                ("Aceptó que la mente es pasiva y solo copia impresiones externas.", "El giro copernicano de Kant afirma justamente el papel activo de las estructuras del sujeto."),
                ("Concluyó que las matemáticas son meras opiniones subjetivas.", "Kant defendió los juicios sintéticos a priori como base objetiva de las matemáticas."),
            ],
            desarrollo_paso_a_paso_md="1. Recuerda la síntesis crítica de Kant: materia empírica (experiencia) + forma a priori (razón/sujeto).",
        ),
        _crear_reactivo_conceptual(
            slug="fil-eti-epi-var2",
            tema_slug="estetica-y-etica",
            examen_slug="unam-area-4",
            concepto_clave="epistemologia-racionalismo-empirismo",
            es_variacion=True,
            enunciado_md=(
                "En estética filosófica (Burke y Kant), ¿qué categoría describe la experiencia ante algo "
                "desmesurado o abrumador —como una tormenta en alta mar— que mezcla sobrecogimiento y asombro?"
            ),
            estimulo_tipo="ninguno",
            estimulo_contenido=None,
            correcta_pos=3,
            correcta=(
                "Lo sublime.",
                "A diferencia de lo bello (armonía y medida), lo sublime surge ante la inmensidad o fuerza desbordante contemplada con distancia estética.",
            ),
            distractores=[
                ("Lo pintoresco.", "Lo pintoresco alude a lo variado, irregular y amable, no a la desmesura sobrecogedora."),
                ("Lo cómico.", "Lo cómico produce risa mediante contraste o incongruencia ligera, no sobrecogimiento."),
                ("Lo bello clásico exclusivamente simétrico.", "Lo bello clásico se asocia a proporción y serenidad, no a magnitud abrumadora."),
            ],
            desarrollo_paso_a_paso_md="1. Distingue lo bello (proporción, armonía) de lo sublime (inmensidad, asombro y sobrecogimiento).",
        ),
    ]
