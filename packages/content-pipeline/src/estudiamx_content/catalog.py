"""Catálogo canónico de UUIDs y slugs sincronizado con 0003_seed_catalogo_oficial_mvp.sql."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExamenCatalogo:
    id: str
    slug: str
    nombre: str
    num_incisos: int


@dataclass(frozen=True)
class TemaCatalogo:
    id: str
    materia_slug: str
    slug: str
    nombre: str
    es_ciencia_exacta: bool


EXAMENES_OLA_1: dict[str, ExamenCatalogo] = {
    "unam-area-4": ExamenCatalogo(
        id="30000000-0000-4000-8000-000000000004",
        slug="unam-area-4",
        nombre="Examen de Selección UNAM — Área 4",
        num_incisos=4,
    ),
    "ipn-area-1": ExamenCatalogo(
        id="30000000-0000-4000-8000-000000000005",
        slug="ipn-area-1",
        nombre="Examen de Admisión IPN — Área 1 (IyCFM)",
        num_incisos=4,
    ),
    "uam-cad": ExamenCatalogo(
        id="30000000-0000-4000-8000-000000000008",
        slug="uam-cad",
        nombre="Examen de Selección UAM — División CAD",
        num_incisos=5,
    ),
    "inbal-esmeralda-av": ExamenCatalogo(
        id="30000000-0000-4000-8000-000000000009",
        slug="inbal-esmeralda-av",
        nombre="Concurso de Selección INBAL — ENPEG Artes Visuales",
        num_incisos=4,
    ),
}

TEMAS_CANONICOS: dict[str, TemaCatalogo] = {
    # Matemáticas
    "aritmetica-algebra-basica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000001",
        materia_slug="matematicas",
        slug="aritmetica-algebra-basica",
        nombre="Aritmética y álgebra básica",
        es_ciencia_exacta=True,
    ),
    "ecuaciones-y-funciones": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000002",
        materia_slug="matematicas",
        slug="ecuaciones-y-funciones",
        nombre="Ecuaciones, desigualdades y funciones",
        es_ciencia_exacta=True,
    ),
    "geometria-y-trigonometria": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000003",
        materia_slug="matematicas",
        slug="geometria-y-trigonometria",
        nombre="Geometría euclidiana y trigonometría",
        es_ciencia_exacta=True,
    ),
    "geometria-analitica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000004",
        materia_slug="matematicas",
        slug="geometria-analitica",
        nombre="Geometría analítica (recta y cónicas)",
        es_ciencia_exacta=True,
    ),
    "calculo-diferencial-integral": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000005",
        materia_slug="matematicas",
        slug="calculo-diferencial-integral",
        nombre="Cálculo diferencial e integral",
        es_ciencia_exacta=True,
    ),
    # Física
    "cinematica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000006",
        materia_slug="fisica",
        slug="cinematica",
        nombre="Cinemática y vectores",
        es_ciencia_exacta=True,
    ),
    "dinamica-leyes-newton": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000007",
        materia_slug="fisica",
        slug="dinamica-leyes-newton",
        nombre="Dinámica y leyes de Newton",
        es_ciencia_exacta=True,
    ),
    "trabajo-energia-estatica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000008",
        materia_slug="fisica",
        slug="trabajo-energia-estatica",
        nombre="Trabajo, energía y estática",
        es_ciencia_exacta=True,
    ),
    # Química
    "estructura-atomica-enlace": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000009",
        materia_slug="quimica",
        slug="estructura-atomica-enlace",
        nombre="Estructura atómica y enlace químico",
        es_ciencia_exacta=True,
    ),
    "estequiometria-reacciones": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000010",
        materia_slug="quimica",
        slug="estequiometria-reacciones",
        nombre="Estequiometría y reacciones químicas",
        es_ciencia_exacta=True,
    ),
    "quimica-organica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000011",
        materia_slug="quimica",
        slug="quimica-organica",
        nombre="Química orgánica y grupos funcionales",
        es_ciencia_exacta=True,
    ),
    # Historia del Arte y la Arquitectura
    "arte-clasico-y-prehispanico": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000012",
        materia_slug="historia-del-arte",
        slug="arte-clasico-y-prehispanico",
        nombre="Arte clásico, medieval y mesoamericano",
        es_ciencia_exacta=False,
    ),
    "renacimiento-barroco-colonial": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000013",
        materia_slug="historia-del-arte",
        slug="renacimiento-barroco-colonial",
        nombre="Renacimiento, Barroco y arte novohispano",
        es_ciencia_exacta=False,
    ),
    "arte-moderno-contemporaneo": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000014",
        materia_slug="historia-del-arte",
        slug="arte-moderno-contemporaneo",
        nombre="Vanguardias, arte contemporáneo y semiótica visual",
        es_ciencia_exacta=False,
    ),
    # Dibujo y Modelado
    "geometria-plana-escalas": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000015",
        materia_slug="dibujo-y-modelado",
        slug="geometria-plana-escalas",
        nombre="Geometría plana, tipos de línea y escalas",
        es_ciencia_exacta=True,
    ),
    "perspectiva-vistas-volumen": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000016",
        materia_slug="dibujo-y-modelado",
        slug="perspectiva-vistas-volumen",
        nombre="Perspectiva, vistas ortogonales y volumen",
        es_ciencia_exacta=False,
    ),
    # Filosofía
    "logica-y-argumentacion": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000017",
        materia_slug="filosofia",
        slug="logica-y-argumentacion",
        nombre="Lógica, falacias y argumentación",
        es_ciencia_exacta=False,
    ),
    "estetica-y-etica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000018",
        materia_slug="filosofia",
        slug="estetica-y-etica",
        nombre="Estética, ética y problemas del conocimiento",
        es_ciencia_exacta=False,
    ),
}

MATERIAS_IDS: dict[str, str] = {
    "matematicas": "70000000-0000-4000-8000-000000000001",
    "espanol": "70000000-0000-4000-8000-000000000002",
    "fisica": "70000000-0000-4000-8000-000000000003",
    "quimica": "70000000-0000-4000-8000-000000000004",
    "biologia": "70000000-0000-4000-8000-000000000005",
    "historia-universal": "70000000-0000-4000-8000-000000000006",
    "historia-de-mexico": "70000000-0000-4000-8000-000000000007",
    "literatura": "70000000-0000-4000-8000-000000000008",
    "geografia": "70000000-0000-4000-8000-000000000009",
    "filosofia": "70000000-0000-4000-8000-000000000010",
    "competencia-escrita": "70000000-0000-4000-8000-000000000011",
    "competencia-lectora": "70000000-0000-4000-8000-000000000012",
    "ingles": "70000000-0000-4000-8000-000000000013",
    "razonamiento-verbal": "70000000-0000-4000-8000-000000000014",
    "razonamiento-matematico": "70000000-0000-4000-8000-000000000015",
    "historia-del-arte": "70000000-0000-4000-8000-000000000016",
    "dibujo-y-modelado": "70000000-0000-4000-8000-000000000017",
}

TEMAS_SIMULACROS_EXTRA: dict[str, TemaCatalogo] = {
    "gramatica-ortografia-comprension": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000019",
        materia_slug="espanol",
        slug="gramatica-ortografia-comprension",
        nombre="Gramática, ortografía y comprensión lectora",
        es_ciencia_exacta=False,
    ),
    "celula-genetica-ecologia": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000020",
        materia_slug="biologia",
        slug="celula-genetica-ecologia",
        nombre="Célula, metabolismo, genética y ecología",
        es_ciencia_exacta=False,
    ),
    "edad-moderna-mundo-contemporaneo": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000021",
        materia_slug="historia-universal",
        slug="edad-moderna-mundo-contemporaneo",
        nombre="Edad Moderna, revoluciones y mundo contemporáneo",
        es_ciencia_exacta=False,
    ),
    "independencia-reforma-revolucion": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000022",
        materia_slug="historia-de-mexico",
        slug="independencia-reforma-revolucion",
        nombre="Independencia, Reforma, Revolución y México moderno",
        es_ciencia_exacta=False,
    ),
    "generos-corrientes-literarias": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000023",
        materia_slug="literatura",
        slug="generos-corrientes-literarias",
        nombre="Géneros literarios, figuras retóricas y corrientes",
        es_ciencia_exacta=False,
    ),
    "geografia-fisica-humana-mexico": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000024",
        materia_slug="geografia",
        slug="geografia-fisica-humana-mexico",
        nombre="Geografía física, población y economía de México",
        es_ciencia_exacta=False,
    ),
    "sintaxis-cohesion-normativa": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000025",
        materia_slug="competencia-escrita",
        slug="sintaxis-cohesion-normativa",
        nombre="Sintaxis, cohesión textual y normativa del español",
        es_ciencia_exacta=False,
    ),
    "comprension-inferencial-critica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000026",
        materia_slug="competencia-lectora",
        slug="comprension-inferencial-critica",
        nombre="Comprensión inferencial, idea principal y síntesis",
        es_ciencia_exacta=False,
    ),
    "reading-comprehension-academic": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000027",
        materia_slug="ingles",
        slug="reading-comprehension-academic",
        nombre="Comprensión lectora y gramática académica en inglés",
        es_ciencia_exacta=False,
    ),
    "analogias-sinonimos-logica-verbal": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000028",
        materia_slug="razonamiento-verbal",
        slug="analogias-sinonimos-logica-verbal",
        nombre="Analogías, relaciones semánticas y comprensión verbal",
        es_ciencia_exacta=False,
    ),
    "series-proporciones-logica-simbolica": TemaCatalogo(
        id="80000000-0000-4000-8000-000000000029",
        materia_slug="razonamiento-matematico",
        slug="series-proporciones-logica-simbolica",
        nombre="Series numéricas, proporciones y lógica matemática",
        es_ciencia_exacta=True,
    ),
}

TODOS_LOS_TEMAS: dict[str, TemaCatalogo] = {
    **TEMAS_CANONICOS,
    **TEMAS_SIMULACROS_EXTRA,
}

