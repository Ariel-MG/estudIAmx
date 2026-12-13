"""Selección de fragmentos relevantes para una pregunta (recuperación léxica sin embeddings)."""

from __future__ import annotations

import re
import unicodedata

from estudiamx_api.material.modelos import FragmentoMaterial

_PALABRAS_VACIAS = {
    "que",
    "qué",
    "como",
    "cómo",
    "cual",
    "cuál",
    "para",
    "por",
    "porque",
    "con",
    "sin",
    "una",
    "uno",
    "unos",
    "unas",
    "los",
    "las",
    "del",
    "este",
    "esta",
    "esto",
    "eso",
    "esa",
    "ese",
    "son",
    "sus",
    "más",
    "mas",
    "pero",
    "sobre",
    "entre",
    "cuando",
    "donde",
    "dónde",
    "hay",
    "tiene",
    "puedes",
    "explica",
    "explicar",
    "dice",
    "documento",
    "guia",
    "guía",
    "material",
}


def terminos(texto: str) -> list[str]:
    """Normaliza (minúsculas, sin acentos) y devuelve términos útiles de 3+ letras."""
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )
    vistos: list[str] = []
    for palabra in re.findall(r"[a-zñ0-9]{3,}", sin_acentos):
        if palabra in _PALABRAS_VACIAS or palabra in vistos:
            continue
        vistos.append(palabra)
    return vistos


def seleccionar_fragmentos(
    fragmentos: list[FragmentoMaterial], consulta: str, *, limite_tokens: int
) -> list[FragmentoMaterial]:
    """Fragmentos por relevancia hasta `limite_tokens`; si nada coincide, los iniciales.

    El resultado se devuelve en el orden del documento para que MaIA lea con continuidad.
    """
    buscados = terminos(consulta)

    def puntaje(f: FragmentoMaterial) -> int:
        propios = set(terminos(f.texto))
        return sum(1 for t in buscados if t in propios or any(p.startswith(t[:5]) for p in propios))

    puntuados = [(puntaje(f), f) for f in fragmentos]
    relevantes = [p for p in puntuados if p[0] > 0]
    if relevantes:
        candidatos = [f for _, f in sorted(relevantes, key=lambda p: (-p[0], p[1].orden))]
    else:
        candidatos = sorted(fragmentos, key=lambda f: f.orden)
    return _recortar(candidatos, limite_tokens)


def _recortar(candidatos: list[FragmentoMaterial], limite_tokens: int) -> list[FragmentoMaterial]:
    elegidos: list[FragmentoMaterial] = []
    usados = 0
    for f in candidatos:
        if elegidos and usados + f.tokens_estimados > limite_tokens:
            break
        elegidos.append(f)
        usados += f.tokens_estimados
    return sorted(elegidos, key=lambda f: f.orden)
