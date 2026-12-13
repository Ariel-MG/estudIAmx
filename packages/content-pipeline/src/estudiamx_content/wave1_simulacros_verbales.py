"""Ampliación del banco de Simulacros (Ola 1) — Español, Biología, Historia, Literatura, Geografía, Inglés y Razonamiento Verbal."""

from __future__ import annotations

from estudiamx_content.models import ReactivoDraft
from estudiamx_content.wave1_humanidades import _crear_reactivo_conceptual

# Cada tupla de banco conceptual:
# (enunciado, correcta_texto, correcta_exp, [(dist_texto, dist_exp), ...], desarrollo)
BancoItem = tuple[str, str, str, list[tuple[str, str]], str]


def _expandir_banco(
    *,
    prefijo: str,
    tema_slug: str,
    examen_slug: str,
    concepto_clave: str,
    casos: list[BancoItem],
    cantidad: int,
) -> list[ReactivoDraft]:
    """Construye `cantidad` reactivos verificados a partir de casos base con variaciones equivalentes."""
    items: list[ReactivoDraft] = []
    num_incisos = 5 if examen_slug == "uam-cad" else 4
    marcos_variacion = (
        "",
        "En un examen de admisión, ",
        "Considerando la norma académica vigente, ",
        "Desde el enfoque disciplinar de bachillerato, ",
    )

    for idx in range(cantidad):
        base = casos[idx % len(casos)]
        ciclo = idx // len(casos)
        enunciado_base, corr_txt, corr_exp, dists, desarrollo = base
        if ciclo == 0:
            enunciado = enunciado_base
        else:
            marco = marcos_variacion[ciclo % len(marcos_variacion)]
            primera = enunciado_base[0].lower() + enunciado_base[1:] if enunciado_base[0].isalpha() else enunciado_base
            enunciado = f"{marco}{primera}"

        items.append(
            _crear_reactivo_conceptual(
                slug=f"sim-{prefijo}-{idx + 1:02d}",
                tema_slug=tema_slug,
                examen_slug=examen_slug,
                concepto_clave=f"{concepto_clave}-g{(idx % len(casos)) + 1}",
                es_variacion=ciclo > 0,
                enunciado_md=enunciado,
                estimulo_tipo="ninguno",
                estimulo_contenido=None,
                correcta_pos=idx % num_incisos,
                correcta=(corr_txt, corr_exp),
                distractores=dists,
                desarrollo_paso_a_paso_md=desarrollo,
                tiempo_objetivo_seg=45,
            )
        )
    return items


CASOS_ESPANOL: list[BancoItem] = [
    (
        "¿Qué función de la lengua predomina en la oración: 'Cierra la ventana antes de que empiece a llover'?",
        "Apelativa o conativa",
        "La función apelativa busca influir directamente en la conducta del receptor mediante una orden o petición.",
        [
            ("Referencial o informativa", "La función referencial transmite datos objetivos sin dar una instrucción directa."),
            ("Poética o estética", "La función poética privilegia la forma expresiva del mensaje, no un mandato cotidiano."),
            ("Metalingüística", "La función metalingüística explica el propio código o significado de las palabras."),
        ],
        "1. Detecta el verbo en modo imperativo ('cierra'). 2. El imperativo apunta a la función apelativa.",
    ),
    (
        "¿Cuál de las siguientes palabras es esdrújula y, por tanto, lleva tilde obligatoria?",
        "Brújula",
        "La sílaba tónica es la antepenúltima (brú-ju-la) y todas las palabras esdrújulas se tildan sin excepción.",
        [
            ("Canción", "Es palabra aguda terminada en 'n', no esdrújula."),
            ("Árbol", "Es palabra grave o llana terminada en consonante distinta de 'n' o 's'."),
            ("Reloj", "Es palabra aguda terminada en 'j', por eso no lleva tilde."),
        ],
        "1. Separa en sílabas y ubica la tónica: brú-ju-la (antepenúltima). 2. Toda esdrújula lleva acento gráfico.",
    ),
    (
        "En la oración 'Los estudiantes entregaron el ensayo al profesor', ¿cuál es el objeto directo?",
        "El ensayo",
        "El objeto directo recibe directamente la acción del verbo 'entregaron' (puede sustituirse por 'lo': lo entregaron).",
        [
            ("Los estudiantes", "Cumple la función de sujeto que ejecuta la acción verbal."),
            ("Al profesor", "Es el objeto indirecto o destinatario de la entrega (se sustituye por 'le')."),
            ("Entregaron", "Es el núcleo del predicado verbal, no un complemento."),
        ],
        "1. Pregunta ¿qué entregaron? -> 'el ensayo'. 2. Comprueba con pronombre: 'lo entregaron'.",
    ),
    (
        "Identifica la oración que emplea correctamente el acento diacrítico.",
        "Sé que él trajo más libros para mí.",
        "Tilda correctamente 'sé' (verbo saber), 'él' (pronombre), 'más' (cantidad) y 'mí' (pronombre personal).",
        [
            ("Se que el trajo mas libros para mi.", "Omite todas las tildes diacríticas que distinguen categoría gramatical."),
            ("Sé que él trajo mas libros para mi.", "Faltan tildes en 'más' de cantidad y 'mí' pronombre personal."),
            ("Se que él trajo más libros para mí.", "Falta tilde en 'sé' del verbo saber para diferenciarlo del pronombre 'se'."),
        ],
        "1. Verifica cada monosílabo tónico: sé (saber), él (pronombre), más (cantidad), mí (pronombre).",
    ),
    (
        "¿Qué tipo de nexo introduce la oración subordinada en: 'Estudió toda la semana porque quería mejorar su puntaje'?",
        "Nexo causal",
        "'Porque' introduce la causa o motivo por el cual se realizó la acción principal.",
        [
            ("Nexo concesivo", "Los nexos concesivos como 'aunque' expresan un obstáculo que no impide la acción."),
            ("Nexo condicional", "Los nexos condicionales como 'si' plantean un requisito hipotético."),
            ("Nexo adversativo", "Los nexos adversativos como 'pero' oponen dos ideas contrarias."),
        ],
        "1. Pregunta ¿por qué estudió? -> la cláusula con 'porque' expresa causa (nexo causal).",
    ),
    (
        "Selecciona el enunciado sin errores de concordancia gramatical.",
        "La mayoría de los aspirantes asistió a la plática informativa.",
        "El núcleo del sujeto singular 'mayoría' concuerda adecuadamente con el verbo en singular 'asistió'.",
        [
            ("Hubieron muchos cambios en el calendario escolar.", "El verbo haber impersonal solo se conjuga en tercera persona del singular ('hubo')."),
            ("La agua fría se derramó sobre el cuaderno.", "Ante sustantivo femenino que inicia con 'a' tónica se usa el artículo 'el' ('el agua')."),
            ("Los problemas económicos fue resuelto ayer.", "Falta concordancia de número entre sujeto plural y verbo singular."),
        ],
        "1. Descarta 'hubieron' impersonal, 'la agua' y la discordancia plural/singular. 2. Confirma 'asistió'.",
    ),
    (
        "¿Cuál es la forma correcta de escribir la expresión que indica consecuencia o causa en una pregunta directa?",
        "¿Por qué no entregaste el reporte a tiempo?",
        "'Por qué' separado y con tilde se emplea en oraciones interrogativas directas e indirectas.",
        [
            ("¿Porque no entregaste el reporte a tiempo?", "'Porque' junto y sin tilde es conjunción causal para responder, no preguntar."),
            ("¿Porqué no entregaste el reporte a tiempo?", "'Porqué' junto y con tilde es sustantivo equivalente a 'motivo' (el porqué)."),
            ("¿Por que no entregaste el reporte a tiempo?", "'Por que' separado y sin tilde equivale a 'por el cual', no a interrogación."),
        ],
        "1. Distingue los cuatro usos: pregunta ('por qué'), respuesta ('porque'), sustantivo ('el porqué').",
    ),
    (
        "En un texto expositivo, ¿cuál es la función principal del párrafo de introducción?",
        "Presentar el tema central, su relevancia y el enfoque que seguirá el desarrollo.",
        "La introducción delimita el objeto de estudio y orienta la expectativa lectora antes de desarrollar argumentos o datos.",
        [
            ("Cerrar el texto repitiendo literalmente la bibliografía.", "La bibliografía va al final y no sustituye la apertura temática."),
            ("Enumerar únicamente ejemplos secundarios sin mencionar el tema.", "Los ejemplos sin marco temático carecen de función introductoria."),
            ("Incluir notas al pie extensas antes del título.", "Las notas al pie son aclaraciones puntuales, no el propósito del párrafo inicial."),
        ],
        "1. Recuerda la estructura expositiva: introducción (plantea tema), desarrollo (explica), conclusión (sintetiza).",
    ),
    (
        "¿Qué signo de puntuación se usa obligatoriamente para separar elementos de una enumeración cuando alguno ya contiene comas internas?",
        "Punto y coma (;)",
        "El punto y coma jerarquiza miembros complejos de una enumeración que ya incluyen comas internas.",
        [
            ("Guion corto (-)", "El guion corto une palabras compuestas o divide sílabas al final del renglón."),
            ("Signos de exclamación (¡!)", "Expresan énfasis afectivo, no jerarquía en enumeraciones complejas."),
            ("Comillas angulares («»)", "Delimitan citas textuales o usos metalingüísticos, no separan miembros enumerados."),
        ],
        "1. Ante enumeraciones complejas con comas internas, el punto y coma evita ambigüedad de lectura.",
    ),
]

CASOS_BIOLOGIA: list[BancoItem] = [
    (
        "¿Qué organelo celular se encarga principalmente de la respiración aerobia y la síntesis de ATP?",
        "Mitocondria",
        "En la mitocondria ocurren el ciclo de Krebs y la fosforilación oxidativa, generando la mayor parte del ATP celular.",
        [
            ("Ribosoma", "El ribosoma sintetiza proteínas a partir del ARN mensajero, no ejecuta respiración aerobia."),
            ("Lisosoma", "El lisosoma contiene enzimas hidrolíticas para la digestión intracelular."),
            ("Aparato de Golgi", "El aparato de Golgi modifica, clasifica y empaqueta proteínas y lípidos."),
        ],
        "1. Asocia respiración celular aerobia y producción principal de ATP con la mitocondria.",
    ),
    (
        "¿Cuál es la diferencia estructural clave entre una célula procariota y una eucariota?",
        "La célula eucariota posee núcleo delimitado por membrana y organelos membranosos; la procariota no.",
        "En procariotas (bacterias y arqueas) el ADN se halla libre en el nucleoide, sin envoltura nuclear.",
        [
            ("Las procariotas carecen completamente de ADN y ribosomas.", "Toda célula viva posee material genético y ribosomas para sintetizar proteínas."),
            ("Las eucariotas no tienen membrana plasmática.", "Tanto procariotas como eucariotas están rodeadas por membrana plasmática."),
            ("Solo las procariotas realizan fotosíntesis.", "Las plantas y algas son eucariotas fotosintéticas con cloroplastos."),
        ],
        "1. Recuerda el rasgo definitorio: eu-cariota = núcleo verdadero con membrana nuclear.",
    ),
    (
        "Durante la fotosíntesis en las plantas, ¿en qué estructura del cloroplasto ocurre la fase luminosa?",
        "En las membranas de los tilacoides",
        "Los pigmentos fotosintéticos (clorofila) y la cadena de transporte de electrones se alojan en los tilacoides.",
        [
            ("En el estroma exclusivamente", "En el estroma ocurre el ciclo de Calvin (fase independiente de luz), no la captura luminosa."),
            ("En la pared celular de celulosa", "La pared celular da soporte rígido y carece de fotosistemas."),
            ("En la matriz mitocondrial", "La mitocondria realiza respiración celular, no fotosíntesis."),
        ],
        "1. Fase luminosa -> tilacoides (produce ATP, NADPH y O2). 2. Ciclo de Calvin -> estroma.",
    ),
    (
        "¿Qué proceso de división celular genera gametos haploides ($n$) con variabilidad genética por entrecruzamiento?",
        "Meiosis",
        "La meiosis reduce a la mitad el número cromosómico y recombina cromosomas homólogos en la profase I.",
        [
            ("Mitosis", "La mitosis produce dos células hijas diploides genéticamente idénticas para crecimiento y reparación."),
            ("Fisión binaria", "Es la reproducción asexual típica de bacterias sin huso mitótico ni gametos."),
            ("Gemación", "Es una forma de reproducción asexual que no reduce la ploidía a gametos."),
        ],
        "1. Relaciona gametos haploides + entrecruzamiento (crossing-over) exclusivamente con la meiosis.",
    ),
    (
        "En la replicación y transcripción de ácidos nucleicos, ¿qué base nitrogenada está presente en el ARN pero ausente en el ADN?",
        "Uracilo (U)",
        "El ARN sustituye la timina (T) del ADN por uracilo (U), que se aparea con la adenina.",
        [
            ("Adenina (A)", "La adenina es común tanto al ADN como al ARN."),
            ("Guanina (G)", "La guanina forma parte de ambos ácidos nucleicos."),
            ("Citosina (C)", "La citosina se encuentra tanto en el ADN como en el ARN."),
        ],
        "1. ADN: A, T, C, G. 2. ARN: A, U, C, G (el uracilo reemplaza a la timina).",
    ),
    (
        "En un ecosistema terrestre, ¿qué nivel trófico ocupan los organismos autótrofos fotosintéticos como las plantas?",
        "Productores primarios",
        "Los productores transforman energía solar y compuestos inorgánicos en materia orgánica aprovechable por toda la red trófica.",
        [
            ("Consumidores primarios", "Los consumidores primarios son herbívoros que se alimentan de los productores."),
            ("Consumidores secundarios", "Son carnívoros u omnívoros que depredan a los herbívoros."),
            ("Descomponedores", "Hongos y bacterias descomponedoras reciclan materia orgánica muerta."),
        ],
        "1. Todo organismo autótrofo que fija energía inicial en la cadena alimentaria es un productor primario.",
    ),
    (
        "De acuerdo con la teoría de la selección natural de Charles Darwin, ¿qué condición es indispensable para que una población evolucione?",
        "Variabilidad heredable entre individuos y reproducción diferencial ante presiones del ambiente.",
        "Los rasgos heredables que confieren ventaja adaptativa aumentan su frecuencia en generaciones sucesivas.",
        [
            ("Herencia de caracteres adquiridos por uso o desuso en vida.", "Esa hipótesis corresponde al lamarckismo, no a la selección natural darwiniana."),
            ("Ausencia absoluta de mutaciones o diferencias entre individuos.", "Sin variación genética no existe materia prima sobre la cual actúe la selección."),
            ("Generación espontánea de especies nuevas a partir de materia inerte.", "Fue refutada por Pasteur y no forma parte de la teoría evolutiva."),
        ],
        "1. Distingue Darwin (variación heredable + selección diferencial) de Lamarck (uso y desuso).",
    ),
    (
        "¿Qué biomolécula funciona como catalizador biológico específico que disminuye la energía de activación de las reacciones metabólicas?",
        "Enzima (proteína catalítica)",
        "Las enzimas aceleran reacciones químicas sin consumirse al reducir la barrera energética de activación.",
        [
            ("Triglicérido", "Los triglicéridos actúan como reserva energética y aislante térmico, no como catalizadores."),
            ("Celulosa", "Es un polisacárido estructural de la pared vegetal."),
            ("Colesterol", "Es un lípido esteroideo que regula la fluidez de membranas y es precursor hormonal."),
        ],
        "1. Catalizador biológico + reducción de energía de activación = enzima.",
    ),
    (
        "En genética mendeliana, si se cruzan dos individuos heterocigotos ($Aa \\times Aa$) para un rasgo de dominancia completa, ¿qué proporción fenotípica se espera?",
        "3 dominantes : 1 recesivo",
        "El cuadro de Punnett arroja $AA, Aa, Aa, aa$: tres fenotipos dominantes por cada fenotipo recesivo.",
        [
            ("1 dominante : 1 recesivo", "Esa proporción corresponde al cruce de prueba $Aa \\times aa$."),
            ("100% recesivos", "Solo ocurriría en el cruce $aa \\times aa$."),
            ("2 dominantes : 2 recesivos", "Equivale a 1:1 y no coincide con el cruce de dos heterocigotos."),
        ],
        "1. Cruza $Aa \\times Aa$ -> genotipos 1 AA : 2 Aa : 1 aa -> fenotipos 3 dominantes : 1 recesivo.",
    ),
    (
        "¿Cuál es la función principal de los estomas en las hojas de las plantas vasculares?",
        "Regular el intercambio gaseoso ($\\text{CO}_2$ y $\\text{O}_2$) y la transpiración de vapor de agua.",
        "Las células oclusivas abren y cierran el ostiolo para equilibrar la entrada de $\\text{CO}_2$ y la pérdida hídrica.",
        [
            ("Absorber sales minerales directamente del subsuelo.", "Esa función corresponde a los pelos absorbentes de la raíz."),
            ("Transportar savia elaborada desde la raíz hasta las flores.", "El transporte de azúcares corresponde al floema."),
            ("Producir semillas por fecundación doble.", "La fecundación ocurre en el óvulo dentro de la flor, no en los estomas."),
        ],
        "1. Ubica los estomas en la epidermis foliar y asócialos con intercambio gaseoso y transpiración.",
    ),
]

CASOS_HISTORIA_UNIVERSAL: list[BancoItem] = [
    (
        "¿Qué principio político propuso Montesquieu durante la Ilustración del siglo XVIII para limitar el absolutismo?",
        "La división de poderes en Ejecutivo, Legislativo y Judicial.",
        "Montesquieu formuló el equilibrio entre poderes independientes para impedir la concentración tiránica de autoridad.",
        [
            ("El derecho divino irrestricto de los monarcas.", "El derecho divino justificaba precisamente el absolutismo que la Ilustración combatió."),
            ("La abolición inmediata de toda propiedad privada.", "Montesquieu defendió reformas constitucionales liberales, no la abolición de la propiedad."),
            ("La unificación del poder civil y eclesiástico en un solo emperador.", "La Ilustración promovió la secularización y contrapesos institucionales."),
        ],
        "1. Relaciona 'El espíritu de las leyes' de Montesquieu con la división tripartita de poderes.",
    ),
    (
        "¿Qué proceso económico y tecnológico iniciado en Gran Bretaña en el siglo XVIII transformó la producción artesanal en fabril mecanizada?",
        "La Primera Revolución Industrial",
        "La máquina de vapor, la industria textil y el uso del carbón impulsaron el sistema fabril y la urbanización.",
        [
            ("El mercantilismo medieval gremial", "Los gremios medievales operaban con talleres artesanales regulados, sin mecanización fabril."),
            ("La Contrarreforma católica", "Fue un movimiento religioso del siglo XVI, no una transformación industrial."),
            ("La Guerra Fría", "Fue el conflicto geopolítico bipolar del siglo XX posterior a 1945."),
        ],
        "1. Gran Bretaña + siglo XVIII + máquina de vapor y fábricas = Primera Revolución Industrial.",
    ),
    (
        "¿Qué documento promulgado en agosto de 1789 durante la Revolución Francesa estableció la igualdad jurídica y la soberanía nacional?",
        "La Declaración de los Derechos del Hombre y del Ciudadano",
        "Sintetizó el ideario ilustrado al afirmar que los hombres nacen libres e iguales en derechos y que la soberanía reside en la nación.",
        [
            ("El Tratado de Versalles", "Firmado en 1919 para poner fin a la Primera Guerra Mundial."),
            ("La Paz de Westfalia", "Firmada en 1648 al concluir la Guerra de los Treinta Años."),
            ("La Carta del Atlántico", "Declaración aliada de 1941 durante la Segunda Guerra Mundial."),
        ],
        "1. Ubica agosto de 1789 y la Asamblea Nacional Constituyente francesa -> Declaración de los Derechos del Hombre y del Ciudadano.",
    ),
    (
        "¿Cuál fue una causa directa del estallido de la Primera Guerra Mundial en 1914?",
        "El asesinato del archiduque Francisco Fernando en Sarajevo en un contexto de alianzas militares y tensiones imperialistas.",
        "El atentado detonó el sistema de alianzas (Triple Entente y Triple Alianza) en los Balcanes.",
        [
            ("La invasión alemana a Polonia en septiembre de 1939.", "Ese hecho detonó la Segunda Guerra Mundial, veinticinco años después."),
            ("La crisis de los misiles en Cuba.", "Ocurrió en 1962 durante la Guerra Fría."),
            ("La caída del Muro de Berlín.", "Sucedió en 1989 y marcó el final de la Guerra Fría."),
        ],
        "1. Relaciona 1914 + Sarajevo + sistema de alianzas europeas con el inicio de la Primera Guerra Mundial.",
    ),
    (
        "¿Qué acuerdo internacional de 1919 impuso severas reparaciones económicas y pérdidas territoriales a Alemania tras la Primera Guerra Mundial?",
        "El Tratado de Versalles",
        "Responsabilizó a Alemania del conflicto, limitó su ejército y fijó cuantiosas indemnizaciones.",
        [
            ("El Congreso de Viena", "Reorganizó Europa en 1815 tras la derrota de Napoleón."),
            ("El Pacto de Varsovia", "Alianza militar socialista creada en 1955 durante la Guerra Fría."),
            ("El Tratado de Tordesillas", "Repartió zonas de navegación entre España y Portugal en 1494."),
        ],
        "1. Asocia 1919 + fin de la Gran Guerra + sanciones a Alemania con el Tratado de Versalles.",
    ),
    (
        "¿Qué acontecimiento de octubre de 1929 desencadenó la Gran Depresión a escala mundial?",
        "El desplome de la Bolsa de Valores de Nueva York (Jueves y Martes Negros).",
        "La caída bursátil provocó quiebras bancarias, desempleo masivo y contracción del comercio internacional.",
        [
            ("La creación de la Organización de las Naciones Unidas.", "La ONU se fundó en 1945 tras la Segunda Guerra Mundial."),
            ("La Revolución Rusa de octubre.", "Ocurrió en 1917, doce años antes del crac bursátil."),
            ("La independencia de la India.", "Sucedió en 1947 durante la descolonización de posguerra."),
        ],
        "1. Vincula octubre de 1929 con el crac de Wall Street y la Gran Depresión.",
    ),
    (
        "¿Cuál fue el principal objetivo del Plan Marshall impulsado por Estados Unidos en 1947?",
        "Financiar la reconstrucción económica de Europa Occidental y contener la expansión del bloque soviético.",
        "Combinó ayuda financiera masiva con estrategia geopolítica de contención en el inicio de la Guerra Fría.",
        [
            ("Dividir África en colonias europeas.", "El reparto colonial de África ocurrió en la Conferencia de Berlín (1884-1885)."),
            ("Unificar el bloque socialista bajo dirección de Moscú.", "La respuesta soviética fue el CAME (Comecon), no el Plan Marshall."),
            ("Disolver la OTAN tras la Segunda Guerra Mundial.", "La OTAN se creó después, en 1949, como alianza defensiva occidental."),
        ],
        "1. Plan Marshall (1947) = reconstrucción de Europa Occidental + contención del comunismo.",
    ),
    (
        "¿Qué proceso histórico caracterizó a Asia y África entre 1945 y 1975 tras el debilitamiento de las potencias europeas?",
        "La descolonización y el surgimiento de nuevos Estados independientes.",
        "Movimientos nacionalistas y el desgaste europeo tras la Segunda Guerra Mundial aceleraron la independencia colonial.",
        [
            ("La consolidación del feudalismo europeo.", "El feudalismo pertenece a la Edad Media europea."),
            ("La expansión del Imperio Romano.", "Ocurrió en la Antigüedad clásica."),
            ("El inicio de la Contrarreforma.", "Corresponde al siglo XVI en Europa."),
        ],
        "1. Posguerra (1945-1975) en Asia y África = descolonización e independencias nacionales.",
    ),
    (
        "¿Qué reformas impulsadas por Mijaíl Gorbachov en la década de 1980 aceleraron la transformación y disolución de la URSS?",
        "La Perestroika (reestructuración económica) y la Glasnost (transparencia política).",
        "Ambas políticas buscaron modernizar el sistema soviético, pero abrieron tensiones económicas y nacionalistas que culminaron en 1991.",
        [
            ("El New Deal y la Doctrina Monroe.", "Fueron políticas estadounidenses de 1933 y 1823 respectivamente."),
            ("La Paz Armada y el Plan Schlieffen.", "Corresponden al periodo previo a la Primera Guerra Mundial."),
            ("El Mercantilismo y el Despotismo Ilustrado.", "Pertenecen a los siglos XVII y XVIII."),
        ],
        "1. Asocia a Gorbachov (1985-1991) con Perestroika (economía) y Glasnost (apertura informativa).",
    ),
    (
        "¿Qué hecho simbólico ocurrido en noviembre de 1989 marcó el fin de la división de Europa propia de la Guerra Fría?",
        "La caída del Muro de Berlín",
        "Abrió el paso a la reunificación alemana en 1990 y al colapso de los regímenes del bloque oriental.",
        [
            ("El desembarco de Normandía.", "Ocurrió en junio de 1944 durante la Segunda Guerra Mundial."),
            ("La firma de la Paz de Utrecht.", "Ocurrió en 1713 tras la Guerra de Sucesión Española."),
            ("La Conferencia de Bandung.", "Se celebró en 1955 y originó el Movimiento de Países No Alineados."),
        ],
        "1. Noviembre de 1989 = caída del Muro de Berlín, símbolo del cierre de la Guerra Fría.",
    ),
]

CASOS_HISTORIA_MEXICO: list[BancoItem] = [
    (
        "¿Qué documento redactado por José María Morelos en 1813 planteó la independencia absoluta de América, la abolición de la esclavitud y la división de poderes?",
        "Los Sentimientos de la Nación",
        "Leído ante el Congreso de Chilpancingo, fijó las bases republicanas y sociales de la insurgencia.",
        [
            ("El Plan de Iguala", "Proclamado por Iturbide en 1821 para consumar la independencia bajo una monarquía constitucional."),
            ("El Plan de Ayala", "Proclamado por Emiliano Zapata en 1911 por la restitución de tierras."),
            ("Las Siete Leyes", "Constitución centralista promulgada en 1836."),
        ],
        "1. Morelos + 1813 + Chilpancingo + abolición de la esclavitud = Sentimientos de la Nación.",
    ),
    (
        "¿Qué forma de gobierno estableció la Constitución Federal de los Estados Unidos Mexicanos de 1824?",
        "Una república representativa, popular y federal.",
        "Tras la caída del Primer Imperio de Iturbide, la carta de 1824 organizó al país en estados libres y soberanos con división de poderes.",
        [
            ("Una monarquía absoluta dependiente de España.", "La independencia ya se había consumado en 1821."),
            ("Una república centralista dividida en departamentos.", "Ese modelo fue impuesto posteriormente por las Siete Leyes de 1836."),
            ("Un protectorado bajo el Imperio Francés.", "La intervención francesa ocurrió décadas después, en 1862-1867."),
        ],
        "1. Constitución de 1824 = primera constitución federal republicana de México.",
    ),
    (
        "¿Cuál fue el propósito central de las Leyes de Reforma impulsadas por el gobierno de Benito Juárez entre 1855 y 1860?",
        "Consolidar el Estado laico, separar la Iglesia del Estado y desamortizar bienes corporativos.",
        "Incluyeron la Ley Juárez, la Ley Lerdo y la nacionalización de bienes eclesiásticos y Registro Civil.",
        [
            ("Restablecer los fueros militares y eclesiásticos coloniales.", "La Ley Juárez precisamente suprimió esos fueros en materia civil."),
            ("Entregar la administración pública al Segundo Imperio.", "Los liberales defendieron la república frente a la intervención."),
            ("Crear el ejido colectivo posrevolucionario.", "El reparto ejidal sistemático pertenece al artículo 27 de 1917 y al cardenismo."),
        ],
        "1. Reforma liberal (1855-1860) = separación Iglesia-Estado, supresión de fueros y Estado laico.",
    ),
    (
        "¿Qué modelo económico predominó durante el Porfiriato (1877-1911)?",
        "Crecimiento hacia afuera basado en inversión extranjera, ferrocarriles y exportación de materias primas.",
        "Priorizó la estabilidad política para atraer capital foráneo en minería, ferrocarriles y agricultura de exportación, con alta desigualdad social.",
        [
            ("Sustitución de importaciones con nacionalización petrolera.", "Ese modelo corresponde al periodo posrevolucionario (1940-1970)."),
            ("Economía cerrada basada únicamente en trueque comunitario.", "El Porfiriato integró activamente a México al mercado capitalista mundial."),
            ("Planificación estatal socialista de toda la industria.", "El régimen porfirista defendió concesiones privadas y capital extranjero."),
        ],
        "1. Porfiriato = inversión extranjera + red ferroviaria + exportaciones primarias.",
    ),
    (
        "¿Qué documento proclamado por Francisco I. Madero en 1910 convocó al levantamiento armado contra la reelección de Porfirio Díaz?",
        "El Plan de San Luis",
        "Desconoció las elecciones de 1910 bajo el lema 'Sufragio efectivo, no reelección' y fijó el 20 de noviembre.",
        [
            ("El Plan de Guadalupe", "Proclamado por Venustiano Carranza en 1913 contra Victoriano Huerta."),
            ("El Plan de Tuxtepec", "Proclamado por Porfirio Díaz en 1876 contra Sebastián Lerdo de Tejada."),
            ("El Plan de Ayutla", "Proclamado en 1854 para derrocar a Antonio López de Santa Anna."),
        ],
        "1. Madero + 20 de noviembre de 1910 + antirreeleccionismo = Plan de San Luis.",
    ),
    (
        "¿Qué demanda fundamental defendió el Ejército Libertador del Sur encabezado por Emiliano Zapata en el Plan de Ayala (1911)?",
        "La restitución y dotación de tierras a los pueblos campesinos bajo el lema 'Tierra y Libertad'.",
        "El zapatismo exigió justicia agraria frente al despojo hacendario, rompiendo con Madero por la lentitud del reparto.",
        [
            ("La creación de un imperio constitucional europeo.", "Corresponde a los conservadores del siglo XIX."),
            ("La privatización de todas las tierras comunales.", "El zapatismo defendió precisamente la propiedad comunal y ejidal."),
            ("La anexión de territorios de Centroamérica.", "El Plan de Ayala tuvo alcance agrario y social nacional."),
        ],
        "1. Zapata + Morelos + Plan de Ayala (1911) = restitución agraria a comunidades campesinas.",
    ),
    (
        "¿Qué artículos de la Constitución de 1917 consagraron las garantías sociales pioneras en educación, tierra y trabajo?",
        "Los artículos 3°, 27 y 123.",
        "El artículo 3° estableció la educación laica y gratuita; el 27, la propiedad originaria de la nación y reforma agraria; el 123, los derechos laborales.",
        [
            ("Los artículos 1°, 2° y 4° exclusivamente.", "Esos artículos abordan derechos humanos generales e igualdad, no la tríada social clásica."),
            ("Los artículos 80, 81 y 82.", "Regulan las facultades y requisitos del Poder Ejecutivo."),
            ("Los artículos 130, 131 y 132.", "Tratan sobre relaciones Estado-iglesias y facultades arancelarias."),
        ],
        "1. Tríada social de 1917: Art. 3° (educación), Art. 27 (tierra/subsuelo), Art. 123 (trabajo).",
    ),
    (
        "¿Qué acción emblemática del gobierno de Lázaro Cárdenas ocurrió el 18 de marzo de 1938?",
        "La expropiación petrolera, que recuperó el control nacional de los hidrocarburos.",
        "Ante la negativa de las compañías extranjeras a acatar un laudo laboral, Cárdenas decretó la expropiación con base en el artículo 27.",
        [
            ("La firma del Tratado de Libre Comercio de América del Norte.", "El TLCAN entró en vigor en enero de 1994."),
            ("La promulgación de las Leyes de Reforma.", "Ocurrieron entre 1855 y 1860 con Benito Juárez."),
            ("La fundación de la Real y Pontificia Universidad.", "Ocurrió en el periodo novohispano en 1551."),
        ],
        "1. 18 de marzo de 1938 + Lázaro Cárdenas = Expropiación Petrolera y creación de PEMEX.",
    ),
    (
        "¿Cómo se conoce al periodo de crecimiento económico sostenido con baja inflación e industrialización en México entre 1954 y 1970?",
        "Desarrollo Estabilizador (o 'Milagro Mexicano').",
        "Combinó sustitución de importaciones, estabilidad cambiaria y expansión industrial y urbana.",
        [
            ("Neoliberalismo exportador", "Inició tras la crisis de 1982 con apertura comercial y privatizaciones."),
            ("República Restaurada", "Corresponde al periodo 1867-1876 tras la derrota del Segundo Imperio."),
            ("Maximato", "Fue el periodo 1928-1934 marcado por la influencia política de Plutarco Elías Calles."),
        ],
        "1. 1954-1970 + estabilidad cambiaria + sustitución de importaciones = Desarrollo Estabilizador.",
    ),
    (
        "¿Qué institución autónoma se consolidó en las reformas electorales de la década de 1990 para organizar elecciones federales ciudadanas en México?",
        "El Instituto Federal Electoral (IFE, hoy INE).",
        "Su ciudadanización en 1996 retiró la organización de comicios al Poder Ejecutivo y posibilitó la alternancia política.",
        [
            ("El Tribunal del Santo Oficio.", "Institución colonial abolida definitivamente en el siglo XIX."),
            ("La Casa de Contratación de Sevilla.", "Organismo comercial del imperio español en la época virreinal."),
            ("El Congreso de Chilpancingo.", "Asamblea insurgente convocada por Morelos en 1813."),
        ],
        "1. Reformas electorales de 1990-1996 -> creación y autonomía del IFE (antecedente directo del INE).",
    ),
]

CASOS_LITERATURA: list[BancoItem] = [
    (
        "¿Qué figura retórica aparece en el verso: 'Sus ojos eran dos luceros en la noche'?",
        "Metáfora",
        "Identifica directamente dos realidades distintas ('ojos' y 'luceros') sin usar nexo comparativo como 'como'.",
        [
            ("Símil o comparación", "El símil exige un nexo explícito ('como', 'cual', 'parece')."),
            ("Hipérbaton", "El hipérbaton altera el orden sintáctico habitual de las palabras."),
            ("Onomatopeya", "La onomatopeya imita sonidos reales mediante palabras."),
        ],
        "1. Comprueba si hay nexo comparativo ('como'): no lo hay -> metáfora.",
    ),
    (
        "¿Qué género literario clásico se caracteriza por representarse ante un público mediante diálogos y acotaciones sin narrador principal?",
        "Género dramático",
        "El drama (tragedia, comedia, drama) se concibe para su puesta en escena a través del diálogo y la acción directa.",
        [
            ("Género lírico", "El género lírico expresa la subjetividad y emociones del yo poético, generalmente en verso."),
            ("Género épico o narrativo", "Relata acontecimientos mediados por la voz de un narrador."),
            ("Ensayo académico", "Expone y argumenta una tesis de forma reflexiva, no teatral."),
        ],
        "1. Diálogo + acotaciones + representación escénica = género dramático.",
    ),
    (
        "¿A qué movimiento literario del siglo XIX pertenecen la exaltación del yo, la libertad creadora, el paisaje melancólico y el gusto por lo sublime?",
        "Romanticismo",
        "El Romanticismo reaccionó contra la rigidez neoclásica privilegiando el sentimiento, la imaginación y el individualismo.",
        [
            ("Realismo", "El Realismo buscó retratar objetiva y detalladamente la sociedad cotidiana."),
            ("Neoclasicismo", "El Neoclasicismo impuso normas racionales, didactismo y equilibrio clásico."),
            ("Vanguardismo", "Surgió en el siglo XX rompiendo la sintaxis y formas tradicionales."),
        ],
        "1. Subjetividad + pasión + libertad frente a reglas clásicas = Romanticismo.",
    ),
    (
        "¿Qué figura literaria consiste en atribuir cualidades o acciones humanas a objetos inanimados o fenómenos naturales?",
        "Prosopopeya o personificación",
        "Otorga rasgos humanos (como 'el viento susurra' o 'la noche llora') a seres sin vida.",
        [
            ("Hipérbole", "Consiste en una exageración desmesurada de una cualidad o hecho."),
            ("Aliteración", "Repite sonidos consonánticos o vocálicos con efecto rítmico."),
            ("Antítesis", "Contrapone dos ideas o términos de significado opuesto."),
        ],
        "1. Rasgos humanos en entes no humanos = prosopopeya / personificación.",
    ),
    (
        "¿Quién fue la figura cumbre del Modernismo hispanoamericano con obras como 'Azul...' y 'Prosas profanas'?",
        "Rubén Darío",
        "El poeta nicaragüense renovó la métrica, la musicalidad y el léxico del español a finales del siglo XIX.",
        [
            ("Juan Rulfo", "Narrador mexicano del siglo XX, autor de 'Pedro Páramo' y 'El Llano en llamas'."),
            ("Miguel de Cervantes", "Autor español del Siglo de Oro, creador de 'Don Quijote de la Mancha'."),
            ("Sor Juana Inés de la Cruz", "Poeta novohispana del Barroco del siglo XVII."),
        ],
        "1. Modernismo hispanoamericano + 'Azul...' (1888) = Rubén Darío.",
    ),
    (
        "En la literatura mexicana del siglo XX, ¿qué novela de Juan Rulfo combina voces de ultratumba, fragmentación temporal y el pueblo fantasma de Comala?",
        "Pedro Páramo",
        "Publicada en 1955, es obra clave de la narrativa latinoamericana contemporánea.",
        [
            ("Los de abajo", "Novela de la Revolución Mexicana escrita por Mariano Azuela."),
            ("La región más transparente", "Novela urbana de Carlos Fuentes ambientada en la Ciudad de México."),
            ("El laberinto de la soledad", "Ensayo sobre la identidad mexicana escrito por Octavio Paz."),
        ],
        "1. Juan Rulfo + Comala + estructura fragmentada = 'Pedro Páramo'.",
    ),
    (
        "¿Qué tipo de narrador relata en tercera persona y conoce los pensamientos, emociones y pasado de todos los personajes?",
        "Narrador omnisciente",
        "El narrador omnisciente domina el mundo narrado desde afuera con acceso total a la interioridad de los personajes.",
        [
            ("Narrador protagonista", "Narra en primera persona su propia experiencia con conocimiento limitado."),
            ("Narrador testigo", "Relata lo que observa desde fuera sin conocer los pensamientos ajenos."),
            ("Narrador epistolar", "Presenta la historia mediante cartas escritas por los personajes."),
        ],
        "1. Tercera persona + conocimiento total de pensamientos internos = narrador omnisciente.",
    ),
    (
        "¿Qué corriente literaria de la segunda mitad del siglo XIX buscó describir objetivamente las costumbres, conflictos sociales y psicología cotidiana?",
        "Realismo",
        "Autores como Galdós, Flaubert o Balzac sustituyeron el idealismo romántico por observación social precisa.",
        [
            ("Barroco", "Movimiento del siglo XVII marcado por el artificio verbal y el desengaño."),
            ("Surrealismo", "Vanguardia del siglo XX basada en el automatismo psíquico y los sueños."),
            ("Culteranismo", "Corriente poética barroca encabezada por Luis de Góngora."),
        ],
        "1. Observación objetiva de la sociedad + segunda mitad del s. XIX = Realismo.",
    ),
    (
        "¿Qué figura retórica se observa en: 'Te llamé mil veces ayer y nunca contestaste'?",
        "Hipérbole",
        "Exagera deliberadamente la cantidad de llamadas para enfatizar la insistencia.",
        [
            ("Oxímoron", "Une dos términos contradictorios en una sola expresión (como 'silencio atronador')."),
            ("Sinécdoque", "Designa el todo por la parte o la parte por el todo."),
            ("Anáfora", "Repite una o más palabras al inicio de versos o frases sucesivas."),
        ],
        "1. Exageración evidente con fin expresivo = hipérbole.",
    ),
    (
        "¿Cuál es la característica central de la obra literaria de Sor Juana Inés de la Cruz dentro del Barroco novohispano?",
        "El rigor intelectual, la agudeza conceptual y la defensa del derecho de las mujeres al estudio.",
        "Tanto en su poesía lírica y 'Primero sueño' como en la 'Respuesta a Sor Filotea', combina erudición y defensa racional.",
        [
            ("El rechazo absoluto a la métrica clásica y al soneto.", "Sor Juana dominó magistralmente el soneto, la redondilla y la silva."),
            ("La pertenencia al Realismo socialista del siglo XX.", "Vivió en la Nueva España del siglo XVII."),
            ("El uso exclusivo de prosa periodística sin poesía.", "Su obra abarca poesía, teatro y prosa ensayística."),
        ],
        "1. Sor Juana (siglo XVII) = cima del Barroco novohispano, rigor intelectual y defensa del saber femenino.",
    ),
]

CASOS_GEOGRAFIA: list[BancoItem] = [
    (
        "¿Qué línea imaginaria divide a la Tierra en hemisferio norte y hemisferio sur y sirve de referencia para medir la latitud ($0^\\circ$)?",
        "El Ecuador",
        "La latitud mide la distancia angular hacia el norte o el sur tomando el Ecuador como paralelo $0^\\circ$.",
        [
            ("El Meridiano de Greenwich", "Divide al planeta en hemisferio oriental y occidental y sirve para medir la longitud."),
            ("El Trópico de Cáncer", "Es el paralelo situado a $23^\\circ 27'$ norte."),
            ("El Círculo Polar Ártico", "Se ubica a $66^\\circ 33'$ norte."),
        ],
        "1. Latitud = distancia al Ecuador (norte/sur). 2. Longitud = distancia al Meridiano de Greenwich (este/oeste).",
    ),
    (
        "¿Qué tipo de movimiento de placas tectónicas origina la intensa sismicidad y vulcanismo de la costa del Pacífico mexicano?",
        "Subducción (límite convergente entre la placa de Cocos y la placa Norteamericana).",
        "La placa oceánica de Cocos se hunde bajo la placa continental Norteamericana generando sismos y el Eje Neovolcánico.",
        [
            ("Movimiento divergente de separación en dorsal oceánica.", "Los límites divergentes crean corteza nueva, como en el golfo de California, no la fosa de subducción del Pacífico sur."),
            ("Erosión fluvial exclusivamente superficial.", "La erosión modela el relieve externo, no produce sismos tectónicos profundos."),
            ("Movimiento exclusivamente eólico del desierto.", "El viento no interviene en la dinámica litosférica."),
        ],
        "1. Placa de Cocos hundiéndose bajo la Norteamericana = subducción convergente.",
    ),
    (
        "¿Cuál es la cordillera volcánica que atraviesa México de oeste a este cerca del paralelo $19^\\circ$ N e incluye al Pico de Orizaba y al Popocatépetl?",
        "El Sistema Volcánico Transversal (Eje Neovolcánico).",
        "Reúne las mayores elevaciones del país y divide las regiones norte y sur del territorio mexicano.",
        [
            ("La Sierra Madre Occidental", "Corre de norte a sur paralela al golfo de California y al Pacífico norte."),
            ("La Península de Yucatán", "Es una plataforma calcárea plana sin vulcanismo activo."),
            ("La Llanura Costera del Golfo", "Es una región plana sedimentaria de baja altitud."),
        ],
        "1. Popocatépetl + Pico de Orizaba + orientación oeste-este = Sistema Volcánico Transversal.",
    ),
    (
        "¿Qué factor geográfico explica principalmente que la Ciudad de México tenga clima templado pese a ubicarse en zona intertropical?",
        "La altitud sobre el nivel del mar (~2,240 m).",
        "La temperatura atmosférica disminuye conforme aumenta la altitud en la troposfera.",
        [
            ("Su cercanía inmediata a una corriente marina polar.", "La Ciudad de México se encuentra tierra adentro en una cuenca continental."),
            ("Ubicarse por encima del Círculo Polar Ártico.", "Se localiza alrededor de $19^\\circ$ de latitud norte."),
            ("La ausencia total de radiación solar en verano.", "Recibe radiación solar intensa por su latitud tropical."),
        ],
        "1. A mayor altitud, menor temperatura media -> clima templado en latitud tropical.",
    ),
    (
        "En demografía, ¿qué indicador mide el número de habitantes por kilómetro cuadrado de superficie?",
        "Densidad de población",
        "Resulta de dividir la población total entre el área del territorio ($\\text{hab/km}^2$).",
        [
            ("Tasa bruta de natalidad", "Mide nacimientos vivos por cada mil habitantes en un año."),
            ("Esperanza de vida al nacer", "Indica el promedio de años que viviría un recién nacido."),
            ("Saldo migratorio neto", "Expresa la diferencia entre inmigrantes y emigrantes."),
        ],
        "1. Habitantes / superficie ($\\text{km}^2$) = densidad de población.",
    ),
    (
        "¿A qué sector económico pertenecen la industria manufacturera, la construcción y la generación de energía?",
        "Sector secundario",
        "El sector secundario transforma materias primas en bienes manufacturados o infraestructura.",
        [
            ("Sector primario", "Agrupa actividades extractivas directas como agricultura, ganadería, pesca y minería."),
            ("Sector terciario", "Comprende servicios, comercio, transporte, turismo y educación."),
            ("Sector cuaternario exclusivamente agrícola", "El cuaternario se vincula a investigación e información, no a agricultura."),
        ],
        "1. Primario = extracción; Secundario = transformación/manufactura; Terciario = servicios.",
    ),
    (
        "¿Qué río forma gran parte de la frontera natural norte entre México y Estados Unidos?",
        "Río Bravo (o Río Grande)",
        "Recorre desde Ciudad Juárez-El Paso hasta su desembocadura en el Golfo de México.",
        [
            ("Río Suchiate", "Forma parte de la frontera sur entre México y Guatemala."),
            ("Río Usumacinta", "Fluye en el sureste entre Guatemala, Chiapas y Tabasco."),
            ("Río Lerma", "Es un río interior que nace en el Estado de México y desemboca en el lago de Chapala."),
        ],
        "1. Frontera norte México-EE.UU. = Río Bravo; frontera sur = Suchiate y Usumacinta.",
    ),
    (
        "¿Qué consecuencia directa tiene el movimiento de rotación de la Tierra sobre su propio eje?",
        "La sucesión del día y la noche y los husos horarios.",
        "La rotación completa cada ~24 horas expone alternadamente cada meridiano a la luz solar.",
        [
            ("La sucesión de las cuatro estaciones del año.", "Las estaciones se deben a la traslación combinada con la inclinación del eje terrestre."),
            ("Los eclipses lunares exclusivamente.", "Los eclipses dependen de la alineación Sol-Tierra-Luna."),
            ("La deriva de los continentes.", "La deriva continental responde a corrientes de convección en el manto terrestre."),
        ],
        "1. Rotación (24 h) -> día/noche y husos horarios; Traslación (365 días) -> estaciones.",
    ),
    (
        "¿Cuál es el tipo de clima predominante en el norte de México (Sonora, Chihuahua y Coahuila) debido a la faja de altas presiones subtropicales y sombra orográfica?",
        "Clima seco (árido y semiárido, grupo B de Köppen).",
        "Las cordilleras bloquean la humedad oceánica y las altas presiones inhiben lluvias abundantes.",
        [
            ("Clima polar de tundra", "Solo existe en altas latitudes polares o cumbres de nieves perpetuas."),
            ("Clima ecuatorial lluvioso todo el año", "Corresponde a selvas cercanas al Ecuador, no al norte mexicano."),
            ("Clima templado marítimo subpolar", "Se presenta en costas de latitudes altas como el norte de Europa."),
        ],
        "1. Norte de México (desiertos de Sonora y Chihuahua) = climas secos (B).",
    ),
    (
        "¿Qué fenómeno oceánico-atmosférico altera periódicamente las temperaturas del Pacífico tropical provocando sequías en unas regiones e lluvias intensas en otras?",
        "El Niño — Oscilación del Sur (ENOS).",
        "El calentamiento anómalo de aguas superficiales del Pacífico ecuatorial modifica patrones de viento y precipitación globales.",
        [
            ("La lluvia ácida industrial exclusivamente.", "La lluvia ácida proviene de emisiones de óxidos de azufre y nitrógeno."),
            ("La tectónica de placas divergente.", "Es un proceso geológico interno sin periodicidad climática anual."),
            ("El efecto Coriolis únicamente en los polos.", "Coriolis desvía fluidos por rotación, pero no es el ciclo cálido del Pacífico tropical."),
        ],
        "1. Calentamiento periódico del Pacífico ecuatorial + anomalías de lluvia = El Niño (ENOS).",
    ),
]

CASOS_COMPETENCIA_ESCRITA: list[BancoItem] = [
    (
        "¿Cuál de las siguientes oraciones presenta puntuación correcta en el uso de vocativo?",
        "Estudiantes, revisen sus respuestas antes de entregar el examen.",
        "El vocativo ('Estudiantes') siempre se aísla del resto de la oración mediante coma.",
        [
            ("Estudiantes revisen sus respuestas, antes de entregar el examen.", "Omite la coma después del vocativo y separa innecesariamente el complemento."),
            ("Estudiantes revisen, sus respuestas antes de entregar el examen.", "Separa con coma el verbo de su objeto directo, lo cual es incorrecto."),
            ("Estudiantes revisen sus respuestas antes de entregar, el examen.", "Rompe la unidad entre el verbo 'entregar' y su complemento directo."),
        ],
        "1. El vocativo va aislado con coma y nunca se coloca coma entre verbo y objeto directo.",
    ),
    (
        "Elige el conector textual adecuado para introducir una objeción o contraste en: 'El ensayo tiene datos sólidos; ______, carece de una conclusión clara'.",
        "sin embargo",
        "'Sin embargo' es un conector adversativo que introduce una limitación frente a lo afirmado previamente.",
        [
            ("por consiguiente", "Indica consecuencia lógica, no contraste."),
            ("es decir", "Introduce una reformulación o aclaración equivalente."),
            ("además", "Agrega información en la misma dirección argumentativa."),
        ],
        "1. Detecta la relación de oposición entre datos sólidos y falta de conclusión -> conector adversativo ('sin embargo').",
    ),
    (
        "¿En cuál opción se utiliza correctamente el gerundio en español normativo?",
        "Resolvió los ejercicios repasando primero las fórmulas clave.",
        "Indica una acción simultánea o de modo respecto al verbo principal ('resolvió').",
        [
            ("Se publicó un decreto regulando los horarios del próximo año.", "Uso incorrecto del gerundio con valor adjetivo especificativo (debe decir 'que regula')."),
            ("Entró al salón sentándose diez minutos después en la última fila.", "El gerundio de posterioridad es normativamente incorrecto."),
            ("Compré una caja conteniendo doce lápices de grafito.", "Debe emplearse oración de relativo: 'que contenía doce lápices'."),
        ],
        "1. El gerundio expresa simultaneidad, anterioridad o modo; evita gerundio de posterioridad o especificativo.",
    ),
    (
        "Identifica la oración escrita con ortografía correcta en el uso de 'b' y 'v'.",
        "La nueva biblioteca absorbió la colección de grabados antiguos.",
        "Escribe correctamente 'nueva', 'biblioteca', 'absorbió' y 'grabados'.",
        [
            ("La nueba biblioteca absorvió la colección de gravados antiguos.", "Comete errores en 'nueba', 'absorvió' y 'gravados'."),
            ("La nueva vivlioteca absorbió la colección de grabados antiguos.", "'Biblioteca' se escribe con 'b' en ambas posiciones."),
            ("La nueva biblioteca absorvio la colección de gravados antiguos.", "'Absorbió' lleva 'b' y tilde; 'grabados' (de arte) va con 'b'."),
        ],
        "1. Verifica prefijo 'biblio-', verbo 'absorber' y 'grabado' (estampa artística, con 'b').",
    ),
    (
        "¿Cuál enunciado elimina correctamente el vicio del dequeísmo?",
        "Pienso que debemos practicar con simulacros cronometrados.",
        "El verbo 'pensar' exige complemento directo sin preposición 'de' ('pienso eso' -> 'pienso que').",
        [
            ("Pienso de que debemos practicar con simulacros cronometrados.", "Introduce indebidamente la preposición 'de' ante 'que' (dequeísmo)."),
            ("Creo de que el examen comienza a las nueve.", "'Creer' no rige preposición 'de' en este contexto."),
            ("Me informaron de que no era necesario, pero dijeron de que sí.", "'Dijeron de que' incurre en dequeísmo."),
        ],
        "1. Sustituye la subordinada por 'eso': 'Pienso eso' (sin 'de') -> 'Pienso que'.",
    ),
    (
        "¿Qué opción muestra una redacción concisa sin pleonasmo ni redundancia?",
        "El comité pospuso la entrega final para el viernes.",
        "Expresa la idea con precisión sin duplicar significados.",
        [
            ("El comité pospuso para después la entrega final para el viernes.", "'Posponer' ya significa dejar para después."),
            ("Salió afuera del auditorio para subir arriba al segundo piso.", "'Salir afuera' y 'subir arriba' son pleonasmos redundantes."),
            ("Lo vio con sus propios ojos personales durante la prueba.", "Redundancia innecesaria al acumular 'propios' y 'personales'."),
        ],
        "1. Elimina repeticiones semánticas innecesarias ('salir afuera', 'posponer para después').",
    ),
    (
        "Selecciona la opción que emplea correctamente 'sino' o 'si no'.",
        "No fue un error de cálculo, sino de lectura del enunciado.",
        "'Sino' junto se usa como conjunción adversativa para contraponer un elemento a otro previamente negado.",
        [
            ("No fue un error de cálculo, si no de lectura del enunciado.", "'Si no' separado expresa condición negativa, no contraposición directa."),
            ("Sino repasas hoy, olvidarás la fórmula mañana.", "Al expresar condición ('en caso de que no') debe escribirse separado: 'Si no'."),
            ("Estudia temprano, sino perderás el bloque de práctica.", "Expresa condición negativa, por lo que requiere 'si no' separado."),
        ],
        "1. Contraposición tras negación = 'sino' junto; condición negativa = 'si no' separado.",
    ),
    (
        "¿Qué oración usa correctamente las comillas y la puntuación en una cita textual directa?",
        "El instructivo señala: «Solo se permite lápiz del número 2 y goma blanca».",
        "Introduce la cita con dos puntos y delimita exactamente las palabras textuales con comillas.",
        [
            ("El instructivo señala que, «solo se permite lápiz del número 2».", "No debe colocarse coma entre 'que' y el inicio de la cita subordinada."),
            ("El instructivo señala «solo se permite lápiz del número 2.", "Falta cerrar las comillas de la cita."),
            ("El instructivo: señala «solo se permite lápiz del número 2».", "Los dos puntos no deben separar sujeto y verbo."),
        ],
        "1. Verifica dos puntos antes de cita directa independiente y apertura/cierre simétrico de comillas.",
    ),
    (
        "Identifica la oración con uso correcto de la preposición 'bajo' o locuciones prepositivas.",
        "El proyecto se diseñó con base en las normas oficiales vigentes.",
        "La locución normativa recomendada es 'con base en', no 'en base a'.",
        [
            ("El proyecto se diseñó en base a las normas oficiales vigentes.", "'En base a' es una locución impropia en español normativo."),
            ("De acuerdo a los resultados, faltan dos semanas.", "La forma normativa es 'de acuerdo con', no 'de acuerdo a'."),
            ("Se tomaron medidas bajo ese punto de vista.", "Debe decirse 'desde ese punto de vista'."),
        ],
        "1. Recuerda locuciones normativas: 'con base en', 'de acuerdo con', 'desde el punto de vista'.",
    ),
    (
        "¿Cuál es el orden más claro y cohesivo para un párrafo argumentativo breve?",
        "Afirmación principal (tesis), evidencia o argumento que la sustenta y cierre conclusivo.",
        "Esa progresión facilita la lectura lógica y evita saltos temáticos sin respaldo.",
        [
            ("Conclusión aislada sin evidencias y cambio abrupto de tema.", "Carece de sustento argumentativo y rompe la cohesión."),
            ("Lista desordenada de ejemplos contradictorios sin idea rectora.", "Sin tesis clara el lector no identifica qué se defiende."),
            ("Tres preguntas retóricas sin respuesta ni desarrollo.", "Las preguntas solas no constituyen un argumento desarrollado."),
        ],
        "1. Estructura argumentativa eficaz: tesis -> evidencia/razón -> cierre.",
    ),
]

CASOS_COMPETENCIA_LECTORA: list[BancoItem] = [
    (
        "Texto: 'Aunque la digitalización aceleró el acceso a archivos históricos, muchos acervos regionales siguen sin catalogarse por falta de presupuesto'. ¿Cuál es la idea principal?",
        "El avance digital convive con un rezago de catalogación regional debido a restricciones presupuestales.",
        "Integra tanto el progreso mencionado en la cláusula concesiva como el problema central de los acervos regionales.",
        [
            ("La digitalización eliminó por completo los archivos en papel.", "El texto no afirma que se eliminaran los archivos físicos."),
            ("Todos los archivos regionales cuentan con presupuesto ilimitado.", "Contradice directamente la frase 'por falta de presupuesto'."),
            ("Los archivos históricos ya no tienen utilidad académica.", "No se menciona ni se infiere desinterés académico."),
        ],
        "1. Identifica el núcleo de la cláusula principal: rezago de catalogación regional por presupuesto.",
    ),
    (
        "Texto: 'En las ciudades con transporte público integrado, el uso del automóvil particular disminuye hasta 30%, lo que reduce emisiones y tiempos de traslado'. ¿Qué relación lógica establece el texto?",
        "Causa y efecto entre transporte integrado, menor uso vehicular y reducción de emisiones.",
        "La expresión 'lo que reduce' encadena directamente las consecuencias derivadas del sistema integrado.",
        [
            ("Contradicción entre transporte público y movilidad urbana.", "El texto muestra una relación positiva, no contradictoria."),
            ("Simple enumeración cronológica de fechas históricas.", "No presenta una línea de tiempo ni fechas."),
            ("Comparación literaria basada en metáforas poéticas.", "Es un enunciado expositivo causal con dato cuantitativo."),
        ],
        "1. Localiza el marcador consecutivo 'lo que reduce' -> relación causa-efecto.",
    ),
    (
        "Texto: 'El vidrio reciclado funde a menor temperatura que las materias primas vírgenes; por ello, reutilizar botellas ahorra energía industrial'. ¿Qué se puede inferir válidamente?",
        "Reciclar vidrio reduce el consumo energético necesario en los hornos de fabricación.",
        "Se desprende directamente de que requiere menor temperatura de fundición que la materia virgen.",
        [
            ("El vidrio solo puede reciclarse una única vez antes de degradarse.", "El texto no establece ningún límite de ciclos de reciclaje."),
            ("Las materias primas vírgenes no requieren calor para fundirse.", "Contradice el texto, que indica que funden a mayor temperatura."),
            ("La industria prohibió fabricar botellas de vidrio.", "No existe ninguna mención a prohibiciones."),
        ],
        "1. Vincula menor temperatura de fundición con menor gasto energético en hornos.",
    ),
    (
        "Texto: 'Pese a su fama de alimento moderno, el cacao ya funcionaba en Mesoamérica como bebida ritual y unidad de intercambio comercial'. ¿Cuál es el propósito del autor?",
        "Corregir una percepción actual mostrando el uso histórico diverso del cacao en Mesoamérica.",
        "Contrasta la fama contemporánea con su doble papel prehispánico (ritual y comercial).",
        [
            ("Enseñar una receta industrial de chocolate moderno.", "No describe ningún procedimiento culinario actual."),
            ("Demostrar que el cacao se originó en Europa.", "Sitúa explícitamente su uso antiguo en Mesoamérica."),
            ("Argumentar contra el comercio de productos agrícolas.", "El tono es informativo e histórico, no polémico."),
        ],
        "1. Observa el contraste 'Pese a su fama de alimento moderno...' -> corrige una idea común con contexto histórico.",
    ),
    (
        "Texto: 'Un diseño accesible no solo beneficia a personas con discapacidad visual o motriz; también facilita la lectura en pantallas pequeñas y ambientes con poca luz'. ¿Qué tesis defiende el fragmento?",
        "La accesibilidad mejora la usabilidad para un público más amplio que el grupo inicialmente previsto.",
        "El adverbio 'también' amplía el beneficio hacia condiciones cotidianas como pantallas pequeñas o poca luz.",
        [
            ("La accesibilidad encarece innecesariamente cualquier proyecto digital.", "El texto no menciona costos ni críticas financieras."),
            ("Las pantallas pequeñas hacen innecesario el diseño accesible.", "Afirma lo opuesto: la accesibilidad ayuda justo en pantallas pequeñas."),
            ("El diseño accesible solo aplica a edificios físicos.", "Hace referencia explícita a pantallas y lectura."),
        ],
        "1. Localiza la estructura 'no solo... también...' para sintetizar la tesis inclusiva.",
    ),
    (
        "Texto: 'Cuando un ecosistema pierde a sus depredadores tope, las poblaciones de herbívoros crecen sin control y agotan la vegetación nativa'. ¿Cuál es el efecto final descrito?",
        "Degradación o agotamiento de la vegetación nativa por sobrepoblación de herbívoros.",
        "Describe una cascada trófica: ausencia de depredadores -> exceso de herbívoros -> pérdida vegetal.",
        [
            ("Aumento inmediato de la diversidad de árboles autóctonos.", "El texto señala exactamente lo contrario: agotamiento vegetal."),
            ("Extinción automática de todos los herbívoros.", "Indica que los herbívoros crecen sin control inicialmente."),
            ("Desaparición del clima templado en la región.", "No se menciona ningún cambio climático."),
        ],
        "1. Sigue la cadena causal paso a paso hasta el último eslabón: agotamiento de la vegetación.",
    ),
    (
        "Texto: 'El artículo cita tres encuestas locales, pero omite el tamaño de la muestra y la fecha de levantamiento'. ¿Qué postura adopta quien escribe esta observación?",
        "Crítica metodológica sobre la falta de rigor verificable en las fuentes citadas.",
        "Señala omisiones técnicas concretas (muestra y fecha) que impiden evaluar la validez de los datos.",
        [
            ("Aceptación incondicional de las conclusiones del artículo.", "La conjunción 'pero' introduce un señalamiento crítico."),
            ("Rechazo a cualquier uso de estadísticas en investigación.", "No rechaza las encuestas en sí, sino la ausencia de datos metodológicos."),
            ("Elogio al estilo literario de las encuestas.", "Evalúa rigor metodológico, no estilo literario."),
        ],
        "1. Identifica las carencias señaladas (muestra y fecha) -> evaluación crítica de metodología.",
    ),
    (
        "Texto: 'Dormir menos de seis horas continuas reduce la consolidación de la memoria de trabajo y aumenta los errores por lectura apresurada'. ¿Qué recomendación práctica se deriva directamente?",
        "Priorizar un descanso nocturno adecuado favorece la retención y reduce fallos de atención.",
        "Si dormir poco degrada memoria y atención, cuidar el sueño apoya el desempeño cognitivo.",
        [
            ("Estudiar toda la madrugada antes de un examen mejora la memoria.", "Contradice directamente la evidencia presentada en el texto."),
            ("La memoria de trabajo es independiente de las horas de sueño.", "El texto afirma que depende directamente del descanso."),
            ("Leer más rápido compensa siempre la falta de sueño.", "El texto advierte que la falta de sueño eleva errores por lectura apresurada."),
        ],
        "1. Invierte la relación negativa descrita para obtener la consecuencia práctica válida.",
    ),
    (
        "Texto: 'A diferencia del periódico diario, la revista especializada dispone de mayor plazo editorial para contrastar fuentes y profundizar en análisis'. ¿Qué criterio compara el fragmento?",
        "El tiempo de producción editorial y la profundidad analítica entre ambos medios.",
        "Contrasta la inmediatez del diario frente al mayor margen de verificación y análisis de la revista.",
        [
            ("El precio de venta en quioscos urbanos.", "No se menciona el costo de ningún medio."),
            ("El número de fotografías impresas a color.", "No aborda aspectos gráficos ni fotográficos."),
            ("La antigüedad histórica de la imprenta.", "No menciona historia de la imprenta."),
        ],
        "1. Detecta 'A diferencia de...' y los atributos comparados: plazo editorial y profundidad.",
    ),
    (
        "Texto: 'La cerámica policroma no solo cumplía funciones domésticas; sus motivos geométricos comunicaban linaje y jerarquía social'. ¿Qué significado tiene la palabra 'linaje' en este contexto?",
        "Ascendencia familiar o pertenencia a un grupo social de origen reconocido.",
        "Junto con 'jerarquía social', alude a la pertenencia familiar o estatus heredado.",
        [
            ("Técnica química para cocer barro a alta temperatura.", "No se refiere a un proceso térmico de fabricación."),
            ("Tipo de arcilla blanca extraída de ríos.", "No designa un material mineral."),
            ("Medida de capacidad para almacenar líquidos.", "No es una unidad de volumen."),
        ],
        "1. Usa el contexto inmediato ('comunicaban linaje y jerarquía social') para precisar el sentido léxico.",
    ),
]

CASOS_INGLES: list[BancoItem] = [
    (
        "Read the sentence: 'Although the bridge was built in 1920, it still supports heavy traffic every day.' What does 'Although' express?",
        "Contrast between the bridge's age and its current capacity.",
        "'Although' introduces a concessive contrast: despite being old, the bridge remains functional.",
        [
            ("A cause-and-effect relationship showing why traffic stopped.", "Traffic did not stop; the sentence states it still supports heavy traffic."),
            ("A chronological sequence of future events.", "The sentence contrasts past construction with present use."),
            ("A condition required to demolish the bridge.", "There is no mention of demolition."),
        ],
        "1. Recognize 'Although' as a concessive conjunction introducing contrast.",
    ),
    (
        "Choose the grammatically correct verb form: 'The research team ______ the water samples before the storm arrived.'",
        "had collected",
        "Past perfect ('had collected') expresses an action completed before another past event ('arrived').",
        [
            ("will collect", "Future tense conflicts with 'before the storm arrived' in the past."),
            ("collects", "Simple present does not match the past time frame."),
            ("is collecting", "Present continuous cannot precede a past event."),
        ],
        "1. Action A happened before past Action B ('arrived') -> use past perfect ('had collected').",
    ),
    (
        "Passage: 'Solar panels convert sunlight directly into electricity without burning fossil fuels, which lowers carbon emissions.' What is the main benefit stated?",
        "Clean electricity generation with lower carbon emissions.",
        "The passage directly links solar conversion without fossil fuels to reduced carbon emissions.",
        [
            ("Solar panels operate only during winter nights.", "They require sunlight and no seasonal limit is mentioned."),
            ("Fossil fuels are needed to start every solar panel.", "The text explicitly says 'without burning fossil fuels'."),
            ("Electricity cannot be stored in batteries.", "Batteries are not mentioned in the passage."),
        ],
        "1. Identify the cause ('without burning fossil fuels') and stated benefit ('lowers carbon emissions').",
    ),
    (
        "In the sentence 'The experiment yielded reliable results', which word is the closest synonym of 'reliable'?",
        "Dependable / trustworthy",
        "'Reliable' means consistent and worthy of trust in scientific measurements.",
        [
            ("Unpredictable", "Means erratic or inconsistent, the opposite of reliable."),
            ("Expensive", "Refers to high cost, not trustworthiness."),
            ("Fragile", "Means easily broken, unrelated to data consistency."),
        ],
        "1. Context: scientific results -> 'reliable' = consistent, dependable, trustworthy.",
    ),
    (
        "Select the correct passive voice transformation of: 'Engineers designed the new prototype in Mexico City.'",
        "The new prototype was designed by engineers in Mexico City.",
        "Simple past active ('designed') becomes 'was + past participle' ('was designed') with the object as subject.",
        [
            ("The new prototype is designing engineers in Mexico City.", "Uses active continuous form and reverses the meaning."),
            ("The new prototype has designed by engineers in Mexico City.", "Omits the auxiliary 'been' required for passive voice."),
            ("Engineers were designed by the new prototype in Mexico City.", "Swaps agent and object, creating an illogical meaning."),
        ],
        "1. Move object ('the new prototype') to subject + past 'be' ('was') + participle ('designed').",
    ),
    (
        "Passage: 'Urban parks absorb rainwater and cool surrounding neighborhoods during heat waves.' What can be inferred about cities with very few parks?",
        "They are more likely to experience stronger urban heat and surface runoff.",
        "Removing the cooling and water-absorption functions of parks increases heat and runoff risk.",
        [
            ("They never experience rainfall during summer.", "Parks absorb rainwater; their absence does not stop rain."),
            ("They always have lower temperatures than forests.", "Contradicts the cooling effect attributed to parks."),
            ("They cannot build public transportation.", "Public transportation is unrelated to the passage."),
        ],
        "1. Invert the stated benefits of parks (absorption + cooling) to draw the valid inference.",
    ),
    (
        "Complete the conditional sentence: 'If the lab receives the new microscope next week, students ______ cell division in detail.'",
        "will observe",
        "First conditional (real future possibility): 'If + present simple, will + base verb'.",
        [
            ("observed", "Simple past does not match a real future conditional."),
            ("would have observed", "Third conditional refers to unreal past situations."),
            ("observing", "A bare participle cannot serve as the main finite verb."),
        ],
        "1. Identify First Conditional ('If + receives') -> main clause requires 'will + verb'.",
    ),
    (
        "In the sentence 'The museum banned flash photography to preserve delicate pigments', why was flash photography prohibited?",
        "To protect fragile pigments from light damage.",
        "The infinitive of purpose 'to preserve delicate pigments' states the exact reason for the ban.",
        [
            ("To increase ticket sales on weekends.", "Ticket sales are not mentioned."),
            ("Because cameras are heavier than paintings.", "Camera weight is irrelevant to pigment preservation."),
            ("To make the exhibition halls completely dark.", "Banning flash does not mean eliminating ambient lighting."),
        ],
        "1. Locate the purpose clause 'to preserve delicate pigments'.",
    ),
    (
        "Choose the correct preposition: 'Her thesis focuses ______ sustainable materials for low-cost housing.'",
        "on",
        "In academic English, the verb 'focus' collocates with the preposition 'on'.",
        [
            ("at", "'Focus at' is not standard collocation for a research topic."),
            ("between", "'Between' requires two distinct elements."),
            ("under", "'Under' does not express the subject matter of a thesis."),
        ],
        "1. Standard verb-preposition collocation: 'focus on + noun phrase'.",
    ),
    (
        "Passage: 'Unlike printed maps, digital navigation updates routes in real time when traffic jams occur.' What is the main advantage of digital navigation mentioned?",
        "Real-time route adjustment during traffic congestion.",
        "The sentence explicitly contrasts static printed maps with live route updates.",
        [
            ("Digital maps never require electricity or batteries.", "Energy needs are not mentioned and printed maps need none."),
            ("Printed maps update automatically every minute.", "Contradicts the contrast introduced by 'Unlike'."),
            ("Traffic jams disappear when drivers use paper maps.", "Illogical and unsupported by the text."),
        ],
        "1. Spot the contrast ('Unlike printed maps') and extract the stated advantage ('updates routes in real time').",
    ),
]

CASOS_RAZONAMIENTO_VERBAL_UAM: list[BancoItem] = [
    (
        "Completa la analogía: ARQUITECTO es a PLANO como COMPOSITOR es a ______.",
        "PARTITURA",
        "El arquitecto plasma su obra en un plano; el compositor plasma su obra musical en una partitura.",
        [
            ("ESCENARIO", "Es el espacio de representación, no el documento gráfico de la obra."),
            ("MICRÓFONO", "Es un instrumento técnico de captación de sonido, no el soporte escrito."),
            ("PÚBLICO", "Es el receptor de la obra, no el medio en que se diseña."),
            ("APLAUSO", "Es una reacción posterior del público, no el registro técnico de la pieza."),
        ],
        "1. Identifica la relación creador -> soporte gráfico de diseño: arquitecto:plano :: compositor:partitura.",
    ),
    (
        "Selecciona el sinónimo más preciso de la palabra destacada: 'El jurado emitió un veredicto INAPELABLE'.",
        "Irrevocable",
        "'Inapelable' significa que no admite recurso ni modificación posterior, equivalente a 'irrevocable'.",
        [
            ("Provisional", "Indica carácter temporal y modificable, lo contrario de inapelable."),
            ("Ambiguo", "Significa confuso o con doble sentido, no definitivo."),
            ("Tardío", "Alude al momento de emisión, no a su fuerza definitiva."),
            ("Arbitrario", "Se refiere a falta de fundamento, no a imposibilidad de apelación."),
        ],
        "1. Analiza el prefijo 'in-' + 'apelar' -> que no puede apelarse -> irrevocable.",
    ),
    (
        "Selecciona el antónimo exacto de EFÍMERO:",
        "Duradero",
        "'Efímero' designa lo pasajero o de muy corta duración; su opuesto directo es 'duradero'.",
        [
            ("Fugaz", "Es sinónimo de efímero, no antónimo."),
            ("Breve", "Comparte el mismo campo semántico de corta duración."),
            ("Frágil", "Alude a facilidad para romperse, no directamente al tiempo de permanencia."),
            ("Sutil", "Significa delicado o tenue, sin oposición temporal con efímero."),
        ],
        "1. Efímero = pasajero; antónimo directo = duradero / permanente.",
    ),
    (
        "Completa la analogía: CINCEL es a ESCULTOR como BISTURÍ es a ______.",
        "CIRUJANO",
        "La relación es herramienta de precisión característica -> profesional que la emplea.",
        [
            ("HOSPITAL", "Es el lugar de trabajo, no la persona que usa la herramienta."),
            ("RECETA", "Es un documento médico, no el profesional."),
            ("QUÍMICA", "Es una disciplina científica, no un oficio asociado al bisturí."),
            ("AMBULANCIA", "Es un vehículo de traslado, no el especialista."),
        ],
        "1. Relación instrumento -> especialista: cincel:escultor :: bisturí:cirujano.",
    ),
    (
        "¿Qué término NO pertenece al mismo campo semántico que los demás?",
        "Barómetro",
        "Un barómetro mide presión atmosférica; los otros cuatro son instrumentos de dibujo geométrico.",
        [
            ("Compás", "Instrumento de dibujo técnico para trazar circunferencias."),
            ("Escuadra", "Instrumento geométrico para trazar ángulos y rectas paralelas."),
            ("Escalímetro", "Regla graduada de dibujo técnico para medir a escala."),
            ("Transportador", "Instrumento geométrico para medir y trazar ángulos."),
        ],
        "1. Agrupa cuatro herramientas de dibujo técnico y excluye el instrumento meteorológico (barómetro).",
    ),
    (
        "Completa la analogía: PALABRA es a ORACIÓN como LADRILLO es a ______.",
        "MURO",
        "Relación parte elemental -> estructura construida mediante su combinación ordenada.",
        [
            ("ARCILLA", "Es la materia prima del ladrillo, no la estructura que forma."),
            ("ALBAÑIL", "Es quien construye, no el conjunto resultante."),
            ("HORNO", "Es el lugar donde se cuece el ladrillo."),
            ("ARENA", "Es un ingrediente del mortero, no la estructura final."),
        ],
        "1. Relación unidad -> conjunto construido: palabra:oración :: ladrillo:muro.",
    ),
    (
        "Elige el par de palabras que completa con mayor coherencia la oración: 'Su exposición fue tan ______ que logró ______ incluso a los oyentes más escépticos'.",
        "convincente — persuadir",
        "Una exposición convincente produce lógicamente el efecto de persuadir a quienes dudaban.",
        [
            ("confusa — aclarar", "Una exposición confusa dificulta aclarar ideas."),
            ("monótona — entusiasmar", "La monotonía suele producir aburrimiento, no entusiasmo."),
            ("breve — cansar", "La brevedad no explica el cansancio del auditorio."),
            ("incompleta — satisfacer", "Un trabajo incompleto no suele satisfacer a escépticos."),
        ],
        "1. Verifica coherencia causa-efecto: exposición convincente -> persuadir a escépticos.",
    ),
    (
        "Selecciona el sinónimo más cercano de CONCISO:",
        "Sucinto",
        "Tanto 'conciso' como 'sucinto' expresan brevedad y precisión sin palabras sobrantes.",
        [
            ("Prolijo", "En su acepción frecuente significa extenso o demasiado detallado."),
            ("Redundante", "Repite innecesariamente ideas, opuesto a conciso."),
            ("Oscuro", "Indica falta de claridad comprensiva."),
            ("Verborreico", "Exceso desmedido de palabras, antónimo de conciso."),
        ],
        "1. Conciso = breve y exacto -> sinónimo directo: sucinto.",
    ),
    (
        "Completa la analogía: ÍNDICE es a LIBRO como MENÚ es a ______.",
        "RESTAURANTE",
        "Ambos listan de manera organizada los contenidos u opciones disponibles dentro del todo.",
        [
            ("CUBIERTO", "Es un utensilio, no el catálogo de opciones."),
            ("MESERO", "Es el personal de servicio."),
            ("PROPINA", "Es una gratificación posterior al servicio."),
            ("COCINA", "Es el área de preparación, no el establecimiento cuyo catálogo es el menú."),
        ],
        "1. Relación guía de contenidos -> ámbito: índice:libro :: menú:restaurante.",
    ),
    (
        "¿Qué conclusión se deduce lógicamente de: 'Todos los polígonos regulares tienen lados iguales. Ningún triángulo escaleno tiene lados iguales'?",
        "Ningún triángulo escaleno es un polígono regular.",
        "Si todo regular tiene lados iguales y ningún escaleno los tiene, sus conjuntos son disjuntos.",
        [
            ("Todos los polígonos son triángulos escalenos.", "Contradice directamente ambas premisas."),
            ("Algunos triángulos escalenos son polígonos regulares.", "Es imposible porque carecen de la propiedad necesaria."),
            ("Todo polígono con lados iguales es necesariamente un triángulo.", "También existen cuadrados, pentágonos y hexágonos regulares."),
            ("Ningún triángulo puede ser un polígono regular.", "El triángulo equilátero sí es un polígono regular."),
        ],
        "1. Silogismo categórico (Camestres): Todo A es B; ningún C es B -> ningún C es A.",
    ),
]


def obtener_reactivos_simulacros_verbales() -> list[ReactivoDraft]:
    """Devuelve todos los reactivos verbales, humanísticos, biológicos, históricos e inglés para Simulacros."""
    return [
        # UNAM Área 4 (4 incisos)
        *_expandir_banco(
            prefijo="unam-esp",
            tema_slug="gramatica-ortografia-comprension",
            examen_slug="unam-area-4",
            concepto_clave="sim-unam-espanol",
            casos=CASOS_ESPANOL,
            cantidad=18,
        ),
        *_expandir_banco(
            prefijo="unam-bio",
            tema_slug="celula-genetica-ecologia",
            examen_slug="unam-area-4",
            concepto_clave="sim-unam-biologia",
            casos=CASOS_BIOLOGIA,
            cantidad=10,
        ),
        *_expandir_banco(
            prefijo="unam-hu",
            tema_slug="edad-moderna-mundo-contemporaneo",
            examen_slug="unam-area-4",
            concepto_clave="sim-unam-hist-univ",
            casos=CASOS_HISTORIA_UNIVERSAL,
            cantidad=10,
        ),
        *_expandir_banco(
            prefijo="unam-hm",
            tema_slug="independencia-reforma-revolucion",
            examen_slug="unam-area-4",
            concepto_clave="sim-unam-hist-mex",
            casos=CASOS_HISTORIA_MEXICO,
            cantidad=10,
        ),
        *_expandir_banco(
            prefijo="unam-lit",
            tema_slug="generos-corrientes-literarias",
            examen_slug="unam-area-4",
            concepto_clave="sim-unam-literatura",
            casos=CASOS_LITERATURA,
            cantidad=10,
        ),
        *_expandir_banco(
            prefijo="unam-geo",
            tema_slug="geografia-fisica-humana-mexico",
            examen_slug="unam-area-4",
            concepto_clave="sim-unam-geografia",
            casos=CASOS_GEOGRAFIA,
            cantidad=10,
        ),
        # IPN Área 1 (4 incisos)
        *_expandir_banco(
            prefijo="ipn-ce",
            tema_slug="sintaxis-cohesion-normativa",
            examen_slug="ipn-area-1",
            concepto_clave="sim-ipn-comp-escrita",
            casos=CASOS_COMPETENCIA_ESCRITA,
            cantidad=20,
        ),
        *_expandir_banco(
            prefijo="ipn-cl",
            tema_slug="comprension-inferencial-critica",
            examen_slug="ipn-area-1",
            concepto_clave="sim-ipn-comp-lectora",
            casos=CASOS_COMPETENCIA_LECTORA,
            cantidad=20,
        ),
        *_expandir_banco(
            prefijo="ipn-hm",
            tema_slug="independencia-reforma-revolucion",
            examen_slug="ipn-area-1",
            concepto_clave="sim-ipn-hist-mex",
            casos=CASOS_HISTORIA_MEXICO,
            cantidad=10,
        ),
        *_expandir_banco(
            prefijo="ipn-ing",
            tema_slug="reading-comprehension-academic",
            examen_slug="ipn-area-1",
            concepto_clave="sim-ipn-ingles",
            casos=CASOS_INGLES,
            cantidad=10,
        ),
        *_expandir_banco(
            prefijo="ipn-bio",
            tema_slug="celula-genetica-ecologia",
            examen_slug="ipn-area-1",
            concepto_clave="sim-ipn-biologia",
            casos=CASOS_BIOLOGIA,
            cantidad=10,
        ),
        # UAM CAD (5 incisos A-E)
        *_expandir_banco(
            prefijo="uam-rv",
            tema_slug="analogias-sinonimos-logica-verbal",
            examen_slug="uam-cad",
            concepto_clave="sim-uam-raz-verbal",
            casos=CASOS_RAZONAMIENTO_VERBAL_UAM,
            cantidad=20,
        ),
        # INBAL Artes Visuales (4 incisos)
        *_expandir_banco(
            prefijo="inbal-cl",
            tema_slug="comprension-inferencial-critica",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="sim-inbal-comp-lectora",
            casos=CASOS_COMPETENCIA_LECTORA,
            cantidad=30,
        ),
        *_expandir_banco(
            prefijo="inbal-ce",
            tema_slug="sintaxis-cohesion-normativa",
            examen_slug="inbal-esmeralda-av",
            concepto_clave="sim-inbal-comp-escrita",
            casos=CASOS_COMPETENCIA_ESCRITA,
            cantidad=30,
        ),
    ]
