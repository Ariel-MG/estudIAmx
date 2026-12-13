"""Almacén de archivos de Material personal (Supabase Storage privado).

Ruta canónica: `{aspirante_id}/{material_id}.pdf` dentro del bucket privado
`material-personal`. La política RLS de `storage.objects` (migración 0014) exige que la
primera carpeta sea `auth.uid()`, así que ningún Aspirante puede leer ni borrar archivos ajenos
aunque use la API de Storage directamente.
"""

from __future__ import annotations

from typing import Protocol
from urllib.parse import quote

import httpx

BUCKET_MATERIAL = "material-personal"


class ErrorAlmacen(Exception):
    """El almacén no pudo completar la operación."""


class AlmacenMaterial(Protocol):
    def subir(self, ruta: str, contenido: bytes, tipo: str) -> None: ...

    def descargar(self, ruta: str) -> bytes: ...

    def eliminar(self, ruta: str) -> None: ...

    def existe(self, ruta: str) -> bool: ...


class AlmacenEnMemoria:
    """Almacén para pruebas y desarrollo local sin Supabase."""

    def __init__(self) -> None:
        self.objetos: dict[str, bytes] = {}

    def subir(self, ruta: str, contenido: bytes, tipo: str) -> None:
        self.objetos[ruta] = contenido

    def descargar(self, ruta: str) -> bytes:
        try:
            return self.objetos[ruta]
        except KeyError as exc:
            raise ErrorAlmacen(f"No existe {ruta}") from exc

    def eliminar(self, ruta: str) -> None:
        self.objetos.pop(ruta, None)

    def existe(self, ruta: str) -> bool:
        return ruta in self.objetos


class AlmacenSupabaseStorage:
    """Cliente mínimo de la API REST de Supabase Storage con la llave de servicio del backend.

    La llave de servicio vive solo en FastAPI; el navegador nunca la recibe. El backend siempre
    construye la ruta a partir del `sub` verificado del JWT, nunca de datos del cliente.
    """

    def __init__(
        self,
        *,
        supabase_url: str,
        service_role_key: str,
        bucket: str = BUCKET_MATERIAL,
        cliente: httpx.Client | None = None,
    ) -> None:
        self._base = supabase_url.rstrip("/") + "/storage/v1"
        self._bucket = bucket
        self._headers = {
            "Authorization": f"Bearer {service_role_key}",
            "apikey": service_role_key,
        }
        self._cliente = cliente or httpx.Client(timeout=httpx.Timeout(30.0, connect=5.0))

    def _url(self, ruta: str) -> str:
        return f"{self._base}/object/{self._bucket}/{quote(ruta)}"

    def subir(self, ruta: str, contenido: bytes, tipo: str) -> None:
        res = self._cliente.post(
            self._url(ruta),
            content=contenido,
            headers={**self._headers, "Content-Type": tipo, "x-upsert": "false"},
        )
        if res.status_code >= 400:
            raise ErrorAlmacen(f"Storage respondió HTTP {res.status_code} al subir")

    def descargar(self, ruta: str) -> bytes:
        res = self._cliente.get(self._url(ruta), headers=self._headers)
        if res.status_code >= 400:
            raise ErrorAlmacen(f"Storage respondió HTTP {res.status_code} al descargar")
        return res.content

    def eliminar(self, ruta: str) -> None:
        res = self._cliente.request(
            "DELETE",
            f"{self._base}/object/{self._bucket}",
            json={"prefixes": [ruta]},
            headers=self._headers,
        )
        if res.status_code >= 400 and res.status_code != 404:
            raise ErrorAlmacen(f"Storage respondió HTTP {res.status_code} al borrar")

    def existe(self, ruta: str) -> bool:
        res = self._cliente.head(self._url(ruta), headers=self._headers)
        return res.status_code < 400
