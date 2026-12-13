"""Validador automático del contrato de voz de MaIA (guía de voz del ticket 06 y DESIGN.md §7)."""

from __future__ import annotations

import re
from typing import Literal

FormatoVoz = Literal["explicacion", "sintesis"]

_ADULACION = re.compile(
    r"\b(excelente|increíble|genial|fantástic[oa]|maravillos[oa]|"
    r"(gran|buena|muy buena) (pregunta|duda)|vas muy bien|tú puedes|no te preocupes|"
    r"con esfuerzo y dedicación|sigue (así|adelante))\b",
    re.IGNORECASE,
)
_RELLENO = re.compile(
    r"\b(en el fascinante mundo|es un concepto clave|son muy importantes|"
    r"en la vida diaria|todo llega a su tiempo)\b",
    re.IGNORECASE,
)
_IDENTIDAD = re.compile(
    r"\b(chatbot|bot|tutor ia|asistente( virtual)?|soy una? (ia|inteligencia artificial))\b",
    re.IGNORECASE,
)
_PROMESA = re.compile(
    r"\b(segur[oa] (te quedas|entras|pasas)|estás list[oa] para el examen|"
    r"te garantizo)\b",
    re.IGNORECASE,
)
_CULPA = re.compile(r"\bfallaste\b", re.IGNORECASE)
_EMOJI = re.compile(
    "[\U0001f300-\U0001faff\U00002600-\U000027bf\U0001f000-\U0001f2ff\U0000fe0f]"
)
_INICIO_EXCLAMATIVO = re.compile(r"^\s*¡")
_ENCABEZADO = re.compile(r"^\s*#", re.MULTILINE)
_VINETA = re.compile(r"^\s*([-*•]|\d+[.)])\s+", re.MULTILINE)

MAX_LINEAS_EXPLICACION = 4
MAX_PALABRAS_EXPLICACION = 90
MAX_PALABRAS_PARRAFO_SINTESIS = 80
MAX_VINETAS = 3


def _lineas(texto: str) -> list[str]:
    return [linea for linea in texto.splitlines() if linea.strip()]


def evaluar_voz(texto: str, formato: FormatoVoz) -> list[str]:
    """Devuelve la lista de violaciones; vacía si la respuesta cumple el contrato."""
    violaciones: list[str] = []
    if not texto.strip():
        return ["respuesta vacía"]

    if _INICIO_EXCLAMATIVO.search(texto):
        violaciones.append("opening exclamativo")
    if _ADULACION.search(texto):
        violaciones.append("adulación o motivación vacía")
    if _RELLENO.search(texto):
        violaciones.append("relleno introductorio")
    if _IDENTIDAD.search(texto):
        violaciones.append("se presenta como bot/tutor/asistente")
    if _PROMESA.search(texto):
        violaciones.append("promesa de admisión")
    if _CULPA.search(texto):
        violaciones.append("usa 'fallaste'")
    if _EMOJI.search(texto):
        violaciones.append("emoji decorativo")
    if _ENCABEZADO.search(texto):
        violaciones.append("encabezado Markdown")
    if len(_VINETA.findall(texto)) > MAX_VINETAS:
        violaciones.append("lista inflada")

    lineas = _lineas(texto)
    if formato == "explicacion":
        if len(lineas) > MAX_LINEAS_EXPLICACION:
            violaciones.append(f"más de {MAX_LINEAS_EXPLICACION} líneas")
        if len(texto.split()) > MAX_PALABRAS_EXPLICACION:
            violaciones.append(f"más de {MAX_PALABRAS_EXPLICACION} palabras")
    else:
        accion = [i for i, linea in enumerate(lineas) if linea.strip().startswith("Siguiente paso:")]
        if not accion or accion[-1] != len(lineas) - 1:
            violaciones.append("falta acción concreta final ('Siguiente paso:')")
        else:
            if len(lineas[-1].split()) < 5:
                violaciones.append("acción concreta demasiado vaga")
            cuerpo = lineas[:-1]
            if len(cuerpo) != 1:
                violaciones.append("la síntesis debe ser un solo párrafo")
            elif len(cuerpo[0].split()) > MAX_PALABRAS_PARRAFO_SINTESIS:
                violaciones.append("párrafo de síntesis demasiado largo")
        if len(texto.split()) > MAX_PALABRAS_PARRAFO_SINTESIS + 40:
            violaciones.append("síntesis demasiado larga")

    return violaciones
