"""Orquestación de Material personal: subida, ingesta asíncrona, consulta y borrado total."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

from estudiamx_api.material.almacen import AlmacenEnMemoria, AlmacenMaterial
from estudiamx_api.material.extraccion import (
    ExtractorPdf,
    PdfIlegible,
    extraer_texto_pypdf,
    fragmentar,
)
from estudiamx_api.material.modelos import FragmentoMaterial, Material
from estudiamx_api.material.repositorio import RepositorioMaterial, RepositorioMaterialEnMemoria

logger = logging.getLogger(__name__)

Ejecutor = Callable[[Callable[[], None]], Any]
"""Programa una tarea de ingesta fuera del ciclo de la petición HTTP."""

MENSAJE_SIN_TEXTO = (
    "No encontramos texto seleccionable en este PDF (puede ser un escaneo). "
    "Sube una versión con texto para consultarla con MaIA."
)
MENSAJE_ERROR_GENERICO = "No pudimos procesar este PDF. Bórralo e intenta subirlo de nuevo."


@dataclass(frozen=True)
class ConfigMaterial:
    max_bytes: int = 20 * 1024 * 1024
    max_materiales: int = 20
    max_paginas: int = 400
    # Presupuesto de fragmentos enviados a MaIA por pregunta.
    max_tokens_contexto: int = 12_000


class MaterialInvalido(Exception):
    """El archivo no se acepta (tipo, tamaño o cupo)."""


class MaterialNoEncontrado(Exception):
    """No existe o pertenece a otro Aspirante (indistinguibles a propósito)."""


class MaterialNoListo(Exception):
    """El Material personal aún se procesa o terminó con error."""


def _ejecutor_hilo() -> Ejecutor:
    pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ingesta-material")
    return pool.submit


def _limpiar_nombre(nombre: str) -> str:
    nombre = re.sub(r"[\x00-\x1f\x7f/\\]", "", nombre).strip()
    return (nombre or "material.pdf")[:160]


class MaterialService:
    def __init__(
        self,
        *,
        repositorio: RepositorioMaterial,
        almacen: AlmacenMaterial,
        ejecutor: Ejecutor | None = None,
        extractor: ExtractorPdf | None = None,
        config: ConfigMaterial | None = None,
    ) -> None:
        self._repo = repositorio
        self._almacen = almacen
        self._ejecutor = ejecutor or _ejecutor_hilo()
        self._extractor = extractor or extraer_texto_pypdf
        self.config = config or ConfigMaterial()

    # ------------------------------------------------------------------
    def subir(
        self, aspirante_id: UUID, *, nombre_archivo: str, contenido: bytes, tipo: str
    ) -> Material:
        if tipo.split(";")[0].strip().lower() != "application/pdf" or not contenido.startswith(
            b"%PDF-"
        ):
            raise MaterialInvalido("Solo se aceptan archivos PDF.")
        if len(contenido) > self.config.max_bytes:
            limite_mb = self.config.max_bytes // (1024 * 1024)
            raise MaterialInvalido(f"El PDF supera el límite de {limite_mb} MB.")
        if self._repo.contar(aspirante_id) >= self.config.max_materiales:
            raise MaterialInvalido(
                f"Llegaste al máximo de {self.config.max_materiales} PDFs. Borra alguno para subir otro."
            )
        material_id = uuid4()
        material = Material(
            id=material_id,
            aspirante_id=aspirante_id,
            nombre_archivo=_limpiar_nombre(nombre_archivo),
            ruta_storage=f"{aspirante_id}/{material_id}.pdf",
            tamano_bytes=len(contenido),
        )
        self._almacen.subir(material.ruta_storage, contenido, "application/pdf")
        try:
            self._repo.crear(material)
        except Exception:
            self._almacen.eliminar(material.ruta_storage)
            raise
        self._ejecutor(lambda: self.ingerir(aspirante_id, material_id))
        return material

    def ingerir(self, aspirante_id: UUID, material_id: UUID) -> None:
        material = self._repo.obtener(aspirante_id, material_id)
        if material is None:
            return  # borrado antes de procesarse
        try:
            contenido = self._almacen.descargar(material.ruta_storage)
            paginas = self._extractor(contenido)
            if len(paginas) > self.config.max_paginas:
                self._repo.marcar_error(
                    aspirante_id,
                    material_id,
                    f"El PDF tiene más de {self.config.max_paginas} páginas.",
                )
                return
            fragmentos = fragmentar(paginas)
            if not fragmentos:
                self._repo.marcar_error(aspirante_id, material_id, MENSAJE_SIN_TEXTO)
                return
            self._repo.marcar_listo(
                aspirante_id, material_id, paginas=len(paginas), fragmentos=fragmentos
            )
        except PdfIlegible as exc:
            self._repo.marcar_error(aspirante_id, material_id, str(exc))
        except Exception:
            logger.exception("Material personal: falló la ingesta de %s", material_id)
            try:
                self._repo.marcar_error(aspirante_id, material_id, MENSAJE_ERROR_GENERICO)
            except Exception:  # pragma: no cover - la BD también falló
                logger.exception("Material personal: no se pudo registrar el error")

    # ------------------------------------------------------------------
    def listar(self, aspirante_id: UUID) -> list[Material]:
        return self._repo.listar(aspirante_id)

    def obtener(self, aspirante_id: UUID, material_id: UUID) -> Material:
        material = self._repo.obtener(aspirante_id, material_id)
        if material is None:
            raise MaterialNoEncontrado("Material personal no encontrado.")
        return material

    def eliminar(self, aspirante_id: UUID, material_id: UUID) -> None:
        """Borra archivo + fragmentos + metadatos. Si Storage falla, conserva el registro
        para poder reintentar (nunca deja un archivo huérfano sin forma de borrarlo)."""
        material = self.obtener(aspirante_id, material_id)
        self._almacen.eliminar(material.ruta_storage)
        self._repo.eliminar(aspirante_id, material_id)

    def contexto_consulta(
        self, aspirante_id: UUID, material_id: UUID, consulta: str
    ) -> tuple[Material, list[FragmentoMaterial]]:
        material = self.obtener(aspirante_id, material_id)
        if material.estado != "listo":
            raise MaterialNoListo(
                "Este PDF aún se está procesando."
                if material.estado == "procesando"
                else "Este PDF no se pudo procesar; no se puede consultar."
            )
        fragmentos = self._repo.buscar_fragmentos(
            aspirante_id,
            material_id,
            consulta,
            limite_tokens=self.config.max_tokens_contexto,
        )
        return material, fragmentos


def crear_servicio_material(settings: Any) -> MaterialService:
    """Construye MaterialService desde `Settings` (Supabase Storage + Postgres si existen)."""
    from estudiamx_api.material.almacen import AlmacenSupabaseStorage
    from estudiamx_api.material.repositorio_postgres import RepositorioMaterialPostgres

    almacen: AlmacenMaterial
    if settings.supabase_url and settings.supabase_service_role_key:
        almacen = AlmacenSupabaseStorage(
            supabase_url=settings.supabase_url,
            service_role_key=settings.supabase_service_role_key,
            bucket=settings.material_bucket,
        )
    else:
        almacen = AlmacenEnMemoria()
    repositorio: RepositorioMaterial = (
        RepositorioMaterialPostgres(settings.database_url)
        if settings.database_url
        else RepositorioMaterialEnMemoria()
    )
    return MaterialService(
        repositorio=repositorio,
        almacen=almacen,
        config=ConfigMaterial(
            max_bytes=settings.material_max_mb * 1024 * 1024,
            max_materiales=settings.material_max_por_aspirante,
            max_tokens_contexto=settings.material_max_tokens_contexto,
        ),
    )
