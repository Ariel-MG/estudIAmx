"""Persistencia de Material personal: metadatos + fragmentos indexados, siempre por Aspirante.

Cada operación recibe el `aspirante_id` verificado del JWT y filtra por él; en PostgreSQL las
tablas además tienen RLS forzado (migración 0014) por si alguien consulta con rol
`authenticated` directamente.
"""

from __future__ import annotations

import threading
from dataclasses import replace
from typing import Protocol
from uuid import UUID

from estudiamx_api.material.busqueda import seleccionar_fragmentos
from estudiamx_api.material.modelos import FragmentoMaterial, Material, ahora_utc


class RepositorioMaterial(Protocol):
    def crear(self, material: Material) -> None: ...

    def obtener(self, aspirante_id: UUID, material_id: UUID) -> Material | None: ...

    def listar(self, aspirante_id: UUID) -> list[Material]: ...

    def contar(self, aspirante_id: UUID) -> int: ...

    def marcar_listo(
        self,
        aspirante_id: UUID,
        material_id: UUID,
        *,
        paginas: int,
        fragmentos: list[FragmentoMaterial],
    ) -> bool: ...

    def marcar_error(self, aspirante_id: UUID, material_id: UUID, mensaje: str) -> None: ...

    def buscar_fragmentos(
        self, aspirante_id: UUID, material_id: UUID, consulta: str, *, limite_tokens: int
    ) -> list[FragmentoMaterial]: ...

    def eliminar(self, aspirante_id: UUID, material_id: UUID) -> bool: ...


class RepositorioMaterialEnMemoria:
    def __init__(self) -> None:
        self._materiales: dict[UUID, Material] = {}
        self._fragmentos: dict[UUID, list[FragmentoMaterial]] = {}
        self._lock = threading.Lock()

    def crear(self, material: Material) -> None:
        with self._lock:
            self._materiales[material.id] = replace(material)

    def _propio(self, aspirante_id: UUID, material_id: UUID) -> Material | None:
        material = self._materiales.get(material_id)
        if material is None or material.aspirante_id != aspirante_id:
            return None
        return material

    def obtener(self, aspirante_id: UUID, material_id: UUID) -> Material | None:
        with self._lock:
            material = self._propio(aspirante_id, material_id)
            return replace(material) if material else None

    def listar(self, aspirante_id: UUID) -> list[Material]:
        with self._lock:
            propios = [
                replace(m) for m in self._materiales.values() if m.aspirante_id == aspirante_id
            ]
        return sorted(propios, key=lambda m: m.creado_at, reverse=True)

    def contar(self, aspirante_id: UUID) -> int:
        with self._lock:
            return sum(1 for m in self._materiales.values() if m.aspirante_id == aspirante_id)

    def marcar_listo(
        self,
        aspirante_id: UUID,
        material_id: UUID,
        *,
        paginas: int,
        fragmentos: list[FragmentoMaterial],
    ) -> bool:
        with self._lock:
            material = self._propio(aspirante_id, material_id)
            if material is None:
                return False
            self._fragmentos[material_id] = list(fragmentos)
            material.estado = "listo"
            material.paginas = paginas
            material.fragmentos = len(fragmentos)
            material.tokens_estimados = sum(f.tokens_estimados for f in fragmentos)
            material.error = None
            material.procesado_at = ahora_utc()
            return True

    def marcar_error(self, aspirante_id: UUID, material_id: UUID, mensaje: str) -> None:
        with self._lock:
            material = self._propio(aspirante_id, material_id)
            if material is None:
                return
            material.estado = "error"
            material.error = mensaje
            material.procesado_at = ahora_utc()

    def buscar_fragmentos(
        self, aspirante_id: UUID, material_id: UUID, consulta: str, *, limite_tokens: int
    ) -> list[FragmentoMaterial]:
        with self._lock:
            if self._propio(aspirante_id, material_id) is None:
                return []
            fragmentos = list(self._fragmentos.get(material_id, []))
        return seleccionar_fragmentos(fragmentos, consulta, limite_tokens=limite_tokens)

    def eliminar(self, aspirante_id: UUID, material_id: UUID) -> bool:
        with self._lock:
            if self._propio(aspirante_id, material_id) is None:
                return False
            del self._materiales[material_id]
            self._fragmentos.pop(material_id, None)
            return True

    # Solo para pruebas: inspección del índice completo.
    def total_fragmentos(self) -> int:
        with self._lock:
            return sum(len(v) for v in self._fragmentos.values())
