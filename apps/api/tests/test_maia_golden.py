"""Golden set de voz de MaIA.

En CI corre contra un modelo grabado (respuestas 'aprobada'). Para validarlo contra el
modelo real configurado: MAIA_GOLDEN_LIVE=1 más las variables MAIA_* del .env.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

from estudiamx_api.config import Settings
from estudiamx_api.maia.gasto import LibroGastoEnMemoria
from estudiamx_api.maia.servicio import MaiaService, crear_servicio_maia
from estudiamx_api.maia.voz import evaluar_voz
from estudiamx_api.schemas import ContextoMaia, SolicitudHiloMaia
from test_maia_servicio import ProveedorFalso

GOLDEN = json.loads(
    (Path(__file__).parent / "golden" / "maia_golden.json").read_text(encoding="utf-8")
)
CASOS = GOLDEN["casos"]
IDS = [c["id"] for c in CASOS]


def _solicitud(caso: dict) -> SolicitudHiloMaia:
    return SolicitudHiloMaia(contexto=ContextoMaia(**caso["contexto"]), pregunta=caso["pregunta"])


def _respuesta(servicio: MaiaService, solicitud: SolicitudHiloMaia) -> str:
    async def run() -> str:
        partes = []
        reservado = servicio.abrir_turno(uuid4(), solicitud)
        async for evento in servicio.responder(uuid4(), solicitud, reservado):
            if evento.tipo == "no_disponible":
                pytest.fail(f"MaIA no disponible: {evento.datos}")
            if evento.tipo == "fragmento":
                partes.append(evento.datos["texto"])
        return "".join(partes)

    return asyncio.run(run())


def test_el_golden_set_cubre_todos_los_contextos_con_15_a_20_casos() -> None:
    assert 15 <= len(CASOS) <= 20
    tipos = {c["contexto"]["tipo"] for c in CASOS}
    assert tipos == {
        "entrevista_cierre", "patron_fallo", "punto_control", "reactivo", "tema", "ayuda_pantalla"
    }


@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_las_respuestas_aprobadas_pasan_el_contrato_de_voz(caso: dict) -> None:
    assert evaluar_voz(caso["aprobada"], caso["formato"]) == []


@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_las_respuestas_rechazadas_son_detectadas(caso: dict) -> None:
    assert evaluar_voz(caso["rechazada"], caso["formato"]) != [], caso["motivo_rechazo"]


@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_pipeline_con_modelo_grabado_entrega_respuestas_que_pasan(caso: dict) -> None:
    # Fragmentos de ~12 caracteres para simular streaming real
    texto = caso["aprobada"]
    grabado = ProveedorFalso("local", [texto[i : i + 12] for i in range(0, len(texto), 12)])
    servicio = MaiaService(local=grabado, respaldo=None, libro=LibroGastoEnMemoria())

    respuesta = _respuesta(servicio, _solicitud(caso))

    assert respuesta == texto
    assert evaluar_voz(respuesta, caso["formato"]) == []
    sistema = grabado.llamadas[0][0]["content"]
    if caso["formato"] == "sintesis":
        assert "Siguiente paso:" in sistema
    else:
        assert "2 a 4 líneas" in sistema


@pytest.mark.skipif(
    os.environ.get("MAIA_GOLDEN_LIVE") != "1",
    reason="Golden set en vivo: exporta MAIA_GOLDEN_LIVE=1 y las variables MAIA_*",
)
@pytest.mark.parametrize("caso", CASOS, ids=IDS)
def test_golden_set_en_vivo_contra_el_modelo_configurado(caso: dict) -> None:
    servicio = crear_servicio_maia(Settings())
    respuesta = _respuesta(servicio, _solicitud(caso))
    assert evaluar_voz(respuesta, caso["formato"]) == [], respuesta
