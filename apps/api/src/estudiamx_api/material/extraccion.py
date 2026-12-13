"""Extracción de texto de PDF y fragmentación para el índice de consulta."""

from __future__ import annotations

import io
import re
from collections.abc import Callable

from estudiamx_api.material.modelos import FragmentoMaterial

ExtractorPdf = Callable[[bytes], list[str]]
"""Recibe los bytes del PDF y devuelve el texto de cada página (índice 0 = página 1)."""


class PdfIlegible(Exception):
    """El archivo no es un PDF válido o está cifrado."""


def extraer_texto_pypdf(contenido: bytes) -> list[str]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        lector = PdfReader(io.BytesIO(contenido))
        if lector.is_encrypted:
            raise PdfIlegible("El PDF está protegido con contraseña.")
        return [pagina.extract_text() or "" for pagina in lector.pages]
    except PdfReadError as exc:
        raise PdfIlegible("El archivo no es un PDF válido.") from exc


def estimar_tokens(texto: str) -> int:
    return max(1, len(texto) // 3)


def fragmentar(paginas: list[str], *, max_caracteres: int = 1200) -> list[FragmentoMaterial]:
    """Agrupa párrafos por página en fragmentos de hasta `max_caracteres`."""
    fragmentos: list[FragmentoMaterial] = []
    for numero, texto in enumerate(paginas, start=1):
        limpio = re.sub(r"[ \t]+", " ", texto).strip()
        if not limpio:
            continue
        actual = ""
        for parrafo in (p.strip() for p in re.split(r"\n\s*\n|\n", limpio)):
            if not parrafo:
                continue
            while len(parrafo) > max_caracteres:
                if actual:
                    fragmentos.append(_frag(len(fragmentos), numero, actual))
                    actual = ""
                fragmentos.append(_frag(len(fragmentos), numero, parrafo[:max_caracteres]))
                parrafo = parrafo[max_caracteres:]
            candidato = f"{actual}\n{parrafo}" if actual else parrafo
            if len(candidato) > max_caracteres:
                fragmentos.append(_frag(len(fragmentos), numero, actual))
                actual = parrafo
            else:
                actual = candidato
        if actual:
            fragmentos.append(_frag(len(fragmentos), numero, actual))
    return fragmentos


def _frag(orden: int, pagina: int, texto: str) -> FragmentoMaterial:
    return FragmentoMaterial(
        orden=orden, pagina=pagina, texto=texto, tokens_estimados=estimar_tokens(texto)
    )
