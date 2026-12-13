"""Repositorio PostgreSQL de Material personal (tablas de la migración 0014)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from estudiamx_api.material.busqueda import seleccionar_fragmentos, terminos
from estudiamx_api.material.modelos import FragmentoMaterial, Material

_COLUMNAS = (
    "id, aspirante_id, nombre_archivo, ruta_storage, tamano_bytes, estado, paginas, "
    "fragmentos, tokens_estimados, error, creado_at, procesado_at"
)
_MAX_CANDIDATOS = 60


def _material(fila: dict[str, Any]) -> Material:
    return Material(**fila)


class RepositorioMaterialPostgres:
    def __init__(self, database_url: str) -> None:
        self._pool = ConnectionPool(
            conninfo=database_url, min_size=0, max_size=4, open=True, kwargs={"autocommit": False}
        )

    def close(self) -> None:
        self._pool.close()

    def crear(self, material: Material) -> None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO public.material_personal
                    (id, aspirante_id, nombre_archivo, ruta_storage, tamano_bytes, estado, creado_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    material.id,
                    material.aspirante_id,
                    material.nombre_archivo,
                    material.ruta_storage,
                    material.tamano_bytes,
                    material.estado,
                    material.creado_at,
                ),
            )

    def obtener(self, aspirante_id: UUID, material_id: UUID) -> Material | None:
        with self._pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                f"SELECT {_COLUMNAS} FROM public.material_personal "
                "WHERE id = %s AND aspirante_id = %s",
                (material_id, aspirante_id),
            )
            fila = cur.fetchone()
        return _material(fila) if fila else None

    def listar(self, aspirante_id: UUID) -> list[Material]:
        with self._pool.connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                f"SELECT {_COLUMNAS} FROM public.material_personal "
                "WHERE aspirante_id = %s ORDER BY creado_at DESC",
                (aspirante_id,),
            )
            return [_material(f) for f in cur.fetchall()]

    def contar(self, aspirante_id: UUID) -> int:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM public.material_personal WHERE aspirante_id = %s",
                (aspirante_id,),
            )
            fila = cur.fetchone()
        return int(fila[0]) if fila else 0

    def marcar_listo(
        self,
        aspirante_id: UUID,
        material_id: UUID,
        *,
        paginas: int,
        fragmentos: list[FragmentoMaterial],
    ) -> bool:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM public.material_personal WHERE id = %s AND aspirante_id = %s "
                "FOR UPDATE",
                (material_id, aspirante_id),
            )
            if cur.fetchone() is None:
                return False
            cur.execute(
                "DELETE FROM public.material_personal_fragmentos WHERE material_id = %s",
                (material_id,),
            )
            cur.executemany(
                """
                INSERT INTO public.material_personal_fragmentos
                    (material_id, aspirante_id, orden, pagina, texto, texto_normalizado,
                     tokens_estimados)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        material_id,
                        aspirante_id,
                        f.orden,
                        f.pagina,
                        f.texto,
                        " ".join(terminos(f.texto)),
                        f.tokens_estimados,
                    )
                    for f in fragmentos
                ],
            )
            cur.execute(
                """
                UPDATE public.material_personal
                SET estado = 'listo', paginas = %s, fragmentos = %s, tokens_estimados = %s,
                    error = NULL, procesado_at = now()
                WHERE id = %s AND aspirante_id = %s
                """,
                (
                    paginas,
                    len(fragmentos),
                    sum(f.tokens_estimados for f in fragmentos),
                    material_id,
                    aspirante_id,
                ),
            )
        return True

    def marcar_error(self, aspirante_id: UUID, material_id: UUID, mensaje: str) -> None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE public.material_personal
                SET estado = 'error', error = %s, procesado_at = now()
                WHERE id = %s AND aspirante_id = %s
                """,
                (mensaje[:500], material_id, aspirante_id),
            )

    def buscar_fragmentos(
        self, aspirante_id: UUID, material_id: UUID, consulta: str, *, limite_tokens: int
    ) -> list[FragmentoMaterial]:
        buscados = terminos(consulta)
        with self._pool.connection() as conn, conn.cursor() as cur:
            filas: list[tuple[Any, ...]] = []
            if buscados:
                tsquery = " | ".join(f"{t[:5]}:*" for t in buscados)
                cur.execute(
                    """
                    SELECT orden, pagina, texto, tokens_estimados
                    FROM public.material_personal_fragmentos
                    WHERE aspirante_id = %s AND material_id = %s
                      AND tsv @@ to_tsquery('simple', %s)
                    ORDER BY ts_rank(tsv, to_tsquery('simple', %s)) DESC, orden
                    LIMIT %s
                    """,
                    (aspirante_id, material_id, tsquery, tsquery, _MAX_CANDIDATOS),
                )
                filas = cur.fetchall()
            if not filas:
                cur.execute(
                    """
                    SELECT orden, pagina, texto, tokens_estimados
                    FROM public.material_personal_fragmentos
                    WHERE aspirante_id = %s AND material_id = %s
                    ORDER BY orden
                    LIMIT %s
                    """,
                    (aspirante_id, material_id, _MAX_CANDIDATOS),
                )
                filas = cur.fetchall()
        candidatos = [
            FragmentoMaterial(orden=o, pagina=p, texto=t, tokens_estimados=k)
            for o, p, t, k in filas
        ]
        return seleccionar_fragmentos(candidatos, consulta, limite_tokens=limite_tokens)

    def eliminar(self, aspirante_id: UUID, material_id: UUID) -> bool:
        with self._pool.connection() as conn, conn.cursor() as cur:
            # Fragmentos caen por ON DELETE CASCADE; se borran explícito por claridad.
            cur.execute(
                "DELETE FROM public.material_personal_fragmentos "
                "WHERE material_id = %s AND aspirante_id = %s",
                (material_id, aspirante_id),
            )
            cur.execute(
                "DELETE FROM public.material_personal WHERE id = %s AND aspirante_id = %s",
                (material_id, aspirante_id),
            )
            return cur.rowcount == 1
