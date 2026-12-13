"""Capa 3: Muestreo humano del desarrollador, manifiesto de cuarentena y compuerta de publicación."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from estudiamx_content.models import (
    EstadoReactivo,
    Layer1Result,
    Layer2Result,
    Layer3Result,
    ReactivoDraft,
)


@dataclass
class RegistroCuarentena:
    slug: str
    motivo: str
    reportado_por: str
    timestamp: str = field(default_factory=lambda: datetime.now(tz=UTC).isoformat())


class ManifiestoCuarentena:
    """Registro persistible de reactivos enviados a cuarentena (muestreo o 'Reportar error')."""

    def __init__(self, registros: dict[str, RegistroCuarentena] | None = None) -> None:
        self._registros: dict[str, RegistroCuarentena] = dict(registros or {})

    def agregar(self, slug: str, motivo: str, reportado_por: str = "revisor_humano") -> None:
        self._registros[slug] = RegistroCuarentena(
            slug=slug,
            motivo=motivo,
            reportado_por=reportado_por,
        )

    def liberar(self, slug: str) -> None:
        self._registros.pop(slug, None)

    def esta_en_cuarentena(self, slug: str) -> bool:
        return slug in self._registros

    def listar(self) -> list[RegistroCuarentena]:
        return [self._registros[k] for k in sorted(self._registros.keys())]

    def guardar_json(self, path: Path) -> None:
        payload = {
            "version": 1,
            "total_cuarentena": len(self._registros),
            "registros": [
                {
                    "slug": r.slug,
                    "motivo": r.motivo,
                    "reportado_por": r.reportado_por,
                    "timestamp": r.timestamp,
                }
                for r in self.listar()
            ],
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def cargar_json(cls, path: Path) -> ManifiestoCuarentena:
        data = json.loads(path.read_text(encoding="utf-8"))
        registros = {
            item["slug"]: RegistroCuarentena(
                slug=item["slug"],
                motivo=item["motivo"],
                reportado_por=item["reportado_por"],
                timestamp=item.get("timestamp", ""),
            )
            for item in data.get("registros", [])
        }
        return cls(registros=registros)


def seleccionar_muestra_humana(
    reactivos: list[ReactivoDraft],
    *,
    proporcion: float = 0.2,
    min_por_tema: int = 1,
) -> list[ReactivoDraft]:
    """Selecciona una muestra determinística estratificada por Tema para revisión humana."""
    if not 0 < proporcion <= 1.0:
        raise ValueError("proporcion debe estar en (0, 1].")

    por_tema: dict[str, list[ReactivoDraft]] = {}
    for reactivo in sorted(reactivos, key=lambda r: (r.tema_slug, r.slug)):
        por_tema.setdefault(reactivo.tema_slug, []).append(reactivo)

    muestra: list[ReactivoDraft] = []
    for tema_slug in sorted(por_tema.keys()):
        grupo = por_tema[tema_slug]
        cantidad = max(min_por_tema, round(len(grupo) * proporcion))
        cantidad = min(cantidad, len(grupo))
        muestra.extend(grupo[:cantidad])
    return muestra


def exportar_paquete_muestreo(
    reactivos: list[ReactivoDraft],
    output_dir: Path,
    *,
    proporcion: float = 0.2,
    min_por_tema: int = 1,
    manifiesto: ManifiestoCuarentena | None = None,
) -> dict[str, Path]:
    """Exporta el paquete de muestreo humano (JSON + Markdown) y el manifiesto de cuarentena."""
    output_dir.mkdir(parents=True, exist_ok=True)
    muestra = seleccionar_muestra_humana(
        reactivos,
        proporcion=proporcion,
        min_por_tema=min_por_tema,
    )

    json_path = output_dir / "muestreo_humano.json"
    md_path = output_dir / "muestreo_humano.md"
    cuarentena_path = output_dir / "cuarentena_manifest.json"

    payload: dict[str, Any] = {
        "total_banco": len(reactivos),
        "total_muestra": len(muestra),
        "proporcion_objetivo": proporcion,
        "reactivos": [
            {
                "slug": r.slug,
                "tema_slug": r.tema_slug,
                "examen_slug": r.examen_slug,
                "concepto_clave": r.concepto_clave,
                "es_variacion": r.es_variacion,
                "enunciado_md": r.enunciado_md,
                "respuesta_correcta": r.respuesta_correcta,
                "opciones": [o.model_dump() for o in r.opciones],
            }
            for r in muestra
        ],
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lineas = [
        "# Paquete de muestreo humano (Capa 3 — estudIAmx)",
        "",
        f"- Total en banco: **{len(reactivos)}**",
        f"- Total en muestra: **{len(muestra)}**",
        "",
    ]
    for r in muestra:
        lineas.extend(
            [
                f"## `{r.slug}` ({r.tema_slug} · {r.examen_slug})",
                "",
                f"- [ ] Enunciado claro y sin ambigüedad: {r.enunciado_md}",
                f"- [ ] Respuesta correcta verificada: **{r.respuesta_correcta}**",
                "- [ ] Explicación específica por inciso sin tono adulador",
                "",
            ]
        )
    md_path.write_text("\n".join(lineas), encoding="utf-8")

    (manifiesto or ManifiestoCuarentena()).guardar_json(cuarentena_path)

    return {
        "json": json_path,
        "markdown": md_path,
        "cuarentena": cuarentena_path,
    }


def promover_estado(
    reactivo: ReactivoDraft,
    capa1: Layer1Result,
    capa2: Layer2Result,
    capa3: Layer3Result | None,
    *,
    manifiesto: ManifiestoCuarentena | None = None,
) -> EstadoReactivo:
    """Exige las 3 capas aprobadas y ausencia de cuarentena para promover a 'publicado'."""
    if manifiesto is not None and manifiesto.esta_en_cuarentena(reactivo.slug):
        return "cuarentena"

    if capa3 is not None and capa3.en_cuarentena:
        return "cuarentena"

    if not capa1.aprobado or not capa2.aprobado:
        return "cuarentena"

    if capa3 is None or not capa3.aprobado:
        return "borrador"

    return "publicado"
