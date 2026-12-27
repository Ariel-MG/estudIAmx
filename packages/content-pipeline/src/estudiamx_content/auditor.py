"""Capa 2: Interfaz de auditoría IA independiente (distinta familia de modelo)."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod

from estudiamx_content.catalog import EXAMENES_OLA_1
from estudiamx_content.models import Layer2Result, ReactivoDraft

FAMILIAS_CONOCIDAS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("gemini", ("gemini", "gemma", "palm")),
    ("claude", ("claude", "anthropic")),
    ("openai", ("gpt", "o1", "o3", "o4", "chatgpt")),
    ("qwen", ("qwen",)),
    ("llama", ("llama", "meta-llama")),
    ("mistral", ("mistral", "mixtral", "ministral")),
    ("deepseek", ("deepseek",)),
)

APERTURAS_PROHIBIDAS: tuple[str, ...] = (
    "¡excelente!",
    "excelente pregunta",
    "¡genial!",
    "¡muy bien!",
    "claro que sí",
    "¡felicidades!",
    "¡bravo!",
    "por supuesto!",
)

EMOJI_PATTERN = re.compile(
    "["
    "\U0001f300-\U0001f5ff"
    "\U0001f600-\U0001f64f"
    "\U0001f680-\U0001f6ff"
    "\U0001f900-\U0001f9ff"
    "\U00002600-\U000026ff"
    "\U00002700-\U000027bf"
    "]+",
    flags=re.UNICODE,
)

_SUSTANTIVO_VISUAL = (
    r"(?:l[aá]mina|imagen|diagrama|esquema|gr[aá]fica|ilustraci[oó]n"
    r"|figura(?!\s+(?:ret[oó]rica|literaria|hist[oó]rica|pol[ií]tica|cumbre|central|clave|p[uú]blica)\b))"
)

REFERENCIA_ESTIMULO_VISUAL_PATTERN = re.compile(
    rf"(?:"
    rf"\b(?:observa|mira|analiza|revisa|examina|consulta|ve)\b[^.?!]{{0,60}}\b{_SUSTANTIVO_VISUAL}\b"
    rf"|\b(?:en|de|seg[uú]n|con\s+base\s+en)\s+(?:la|el|esta|este)\s+(?:siguiente\s+)?{_SUSTANTIVO_VISUAL}\b"
    rf"|\b(?:la|el)\s+siguiente\s+{_SUSTANTIVO_VISUAL}\b"
    rf")",
    flags=re.IGNORECASE,
)


def es_svg_valido(contenido: str) -> bool:
    """Verifica que el contenido sea un SVG inline bien delimitado y accesible (<title> o aria-label)."""
    limpio = contenido.strip()
    lower = limpio.lower()
    if not lower.startswith("<svg") or "</svg>" not in lower:
        return False
    return "<title>" in lower or "aria-label=" in lower


def es_url_imagen_segura(contenido: str) -> bool:
    """Verifica que el contenido sea una URL segura (ruta relativa '/' o http(s)://) sin espacios."""
    limpio = contenido.strip()
    if not limpio or any(ch.isspace() for ch in limpio):
        return False
    lower = limpio.lower()
    if lower.startswith("javascript:") or limpio.startswith("//"):
        return False
    return limpio.startswith("/") or lower.startswith(("https://", "http://"))


def detectar_familia_modelo(nombre_modelo: str) -> str:
    """Normaliza el nombre de un modelo a su familia de proveedor/arquitectura."""
    normalizado = nombre_modelo.strip().lower()
    for familia, prefijos in FAMILIAS_CONOCIDAS:
        if any(prefijo in normalizado for prefijo in prefijos):
            return familia
    token = re.split(r"[-_/: ]+", normalizado)[0]
    return token or "desconocida"


class AuditorIA(ABC):
    """Contrato para auditores de Capa 2 (modelo independiente al generador)."""

    def __init__(self, modelo_auditor: str) -> None:
        self.modelo_auditor = modelo_auditor
        self.familia_auditor = detectar_familia_modelo(modelo_auditor)

    @abstractmethod
    def auditar(self, reactivo: ReactivoDraft) -> Layer2Result:
        """Evalúa claridad, español es-MX directo, unicidad y explicaciones por inciso."""


class DeterministicOfflineAuditor(AuditorIA):
    """Adaptador determinístico offline para pruebas y verificación reproducible de Capa 2."""

    def __init__(self, modelo_auditor: str = "claude-3-7-sonnet-auditor") -> None:
        super().__init__(modelo_auditor=modelo_auditor)

    def auditar(self, reactivo: ReactivoDraft) -> Layer2Result:
        familia_generador = detectar_familia_modelo(reactivo.modelo_generador)
        errores: list[str] = []

        # 1) Regla de independencia de familia de modelo
        if familia_generador == self.familia_auditor:
            errores.append(
                f"El auditor ({self.modelo_auditor}, familia '{self.familia_auditor}') "
                f"no puede pertenecer a la misma familia que el generador "
                f"({reactivo.modelo_generador}, familia '{familia_generador}')."
            )

        # 2) Claridad del enunciado y desarrollo
        enunciado = reactivo.enunciado_md.strip()
        if len(enunciado) < 20:
            errores.append("El enunciado es demasiado corto o poco claro (< 20 caracteres).")
        if len(reactivo.desarrollo_paso_a_paso_md.strip()) < 25:
            errores.append("El desarrollo paso a paso es insuficiente (< 25 caracteres).")

        # 3) Tono directo es-MX (sin adulaciones, sin emojis decorativos)
        textos_revisables = [
            ("enunciado_md", enunciado),
            ("desarrollo_paso_a_paso_md", reactivo.desarrollo_paso_a_paso_md),
            *[(f"opcion_{opt.clave}", opt.explicacion_md) for opt in reactivo.opciones],
        ]
        for campo, texto in textos_revisables:
            lower = texto.strip().lower()
            if any(lower.startswith(apertura) or apertura in lower for apertura in APERTURAS_PROHIBIDAS):
                errores.append(f"Tono adulador o relleno prohibido detectado en {campo}.")
            if EMOJI_PATTERN.search(texto):
                errores.append(f"Emoji decorativo prohibido detectado en {campo}.")

        # 4) Formato oficial de incisos por examen de referencia (4 UNAM/IPN/INBAL, 5 UAM)
        examen = EXAMENES_OLA_1.get(reactivo.examen_slug)
        if examen is None:
            errores.append(f"Examen de referencia desconocido: '{reactivo.examen_slug}'.")
        else:
            claves_esperadas = ["A", "B", "C", "D"][: examen.num_incisos]
            if examen.num_incisos == 5:
                claves_esperadas = ["A", "B", "C", "D", "E"]
            claves_actuales = [opt.clave for opt in reactivo.opciones]
            if claves_actuales != claves_esperadas:
                errores.append(
                    f"El examen '{reactivo.examen_slug}' exige incisos {claves_esperadas}, "
                    f"pero el reactivo tiene {claves_actuales}."
                )

        # 5) Respuesta única inequívoca y opciones no duplicadas
        claves = [opt.clave for opt in reactivo.opciones]
        if reactivo.respuesta_correcta not in claves:
            errores.append(
                f"La respuesta_correcta '{reactivo.respuesta_correcta}' no está entre los incisos {claves}."
            )

        textos_norm = [re.sub(r"\s+", " ", opt.texto_md.strip().lower()) for opt in reactivo.opciones]
        if len(set(textos_norm)) != len(textos_norm):
            errores.append("Existen incisos con texto duplicado; la respuesta debe ser inequívoca.")

        # 6) Explicación específica por inciso (única, sustantiva y concisa)
        explicaciones_norm: set[str] = set()
        for opt in reactivo.opciones:
            exp = opt.explicacion_md.strip()
            if len(exp) < 15:
                errores.append(
                    f"La explicación del inciso {opt.clave} es demasiado breve o genérica."
                )
            if len(exp.splitlines()) > 5:
                errores.append(
                    f"La explicación del inciso {opt.clave} excede el límite conciso de 2-4 líneas."
                )
            norm = re.sub(r"\s+", " ", exp.lower())
            if norm in explicaciones_norm:
                errores.append(
                    f"La explicación del inciso {opt.clave} repite otra explicación; debe ser específica por inciso."
                )
            explicaciones_norm.add(norm)

        # 7) Integridad del estímulo visual/LaTeX
        if reactivo.estimulo_tipo != "ninguno":
            if not reactivo.estimulo_contenido or not reactivo.estimulo_contenido.strip():
                errores.append("estimulo_tipo distinto de 'ninguno' requiere estimulo_contenido.")
            elif reactivo.estimulo_tipo in ("svg", "imagen_curada"):
                contenido = reactivo.estimulo_contenido.strip()
                contenido_lower = contenido.lower()
                if (
                    "<script" in contenido_lower
                    or "onload=" in contenido_lower
                    or "onerror=" in contenido_lower
                    or "javascript:" in contenido_lower
                ):
                    errores.append("El estímulo SVG contiene scripts o manejadores de eventos prohibidos.")
                elif reactivo.estimulo_tipo == "svg":
                    if not es_svg_valido(contenido):
                        errores.append(
                            "El estímulo 'svg' debe ser un <svg> válido con <title> o aria-label."
                        )
                elif not (es_svg_valido(contenido) or es_url_imagen_segura(contenido)):
                    errores.append(
                        "El estímulo 'imagen_curada' debe ser un <svg> válido (con <title> o aria-label) "
                        "o una URL segura ('/', 'https://', 'http://')."
                    )
        elif REFERENCIA_ESTIMULO_VISUAL_PATTERN.search(enunciado):
            errores.append(
                "El enunciado pide observar una lámina, imagen, figura, diagrama o esquema, "
                "pero estimulo_tipo es 'ninguno'."
            )

        return Layer2Result(
            aprobado=len(errores) == 0,
            modelo_generador=reactivo.modelo_generador,
            familia_generador=familia_generador,
            modelo_auditor=self.modelo_auditor,
            familia_auditor=self.familia_auditor,
            errores=errores,
        )
