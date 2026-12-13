from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from estudiamx_api.maia.gasto import LibroGastoEnMemoria
from estudiamx_api.maia.proveedores import Fragmento, ProveedorNoDisponible, Uso
from estudiamx_api.maia.servicio import ConfigMaia, EventoMaia, MaiaService, Tarifa
from estudiamx_api.schemas import ContextoMaia, SolicitudHiloMaia

AHORA = datetime(2026, 12, 13, 18, 0, tzinfo=UTC)


class ProveedorFalso:
    def __init__(
        self,
        nombre: str,
        fragmentos: list[str],
        *,
        uso: Uso | None = None,
        falla_antes: Exception | None = None,
        falla_despues_de: int | None = None,
        espera_s: float = 0.0,
    ) -> None:
        self.nombre = nombre
        self.fragmentos = fragmentos
        self.uso = uso
        self.falla_antes = falla_antes
        self.falla_despues_de = falla_despues_de
        self.espera_s = espera_s
        self.llamadas: list[list[dict[str, str]]] = []

    async def transmitir(
        self, mensajes: list[dict[str, str]], *, max_tokens: int
    ) -> AsyncIterator[Fragmento]:
        self.llamadas.append(mensajes)
        if self.espera_s:
            await asyncio.sleep(self.espera_s)
        if self.falla_antes is not None:
            raise self.falla_antes
        for i, texto in enumerate(self.fragmentos):
            if self.falla_despues_de is not None and i == self.falla_despues_de:
                raise ProveedorNoDisponible("se cayó a media respuesta")
            yield Fragmento(texto=texto)
        if self.uso is not None:
            yield Fragmento(uso=self.uso)


def _solicitud(pregunta: str = "No entendí por qué se despeja x primero.", hilo_id=None):
    return SolicitudHiloMaia(
        contexto=ContextoMaia(
            tipo="reactivo",
            titulo="Ecuaciones lineales",
            detalle="Resuelve 2x + 3 = 11. Correcta: C (x = 4).",
        ),
        hilo_id=hilo_id,
        pregunta=pregunta,
    )


ASPIRANTE = uuid4()


def _servicio(local=None, respaldo=None, *, libro=None, tope="5", **config) -> MaiaService:
    return MaiaService(
        local=local,
        respaldo=respaldo,
        libro=libro or LibroGastoEnMemoria(),
        config=ConfigMaia(
            tope_mensual_usd=Decimal(tope),
            tarifa_respaldo=Tarifa(
                usd_por_millon_entrada=Decimal("0.30"),
                usd_por_millon_salida=Decimal("2.50"),
            ),
            **config,
        ),
        reloj=lambda: AHORA,
    )


def _recolectar(servicio: MaiaService, solicitud: SolicitudHiloMaia) -> list[EventoMaia]:
    async def run() -> list[EventoMaia]:
        reservado = servicio.abrir_turno(ASPIRANTE, solicitud)
        return [evento async for evento in servicio.responder(ASPIRANTE, solicitud, reservado)]

    return asyncio.run(run())


def _texto(eventos: list[EventoMaia]) -> str:
    return "".join(e.datos["texto"] for e in eventos if e.tipo == "fragmento")


def test_responde_en_streaming_con_el_llm_local_por_defecto() -> None:
    local = ProveedorFalso("local", ["Despejas x ", "restando 3 ", "en ambos lados."])
    respaldo = ProveedorFalso("respaldo", ["no debería usarse"])

    eventos = _recolectar(_servicio(local, respaldo), _solicitud())

    assert eventos[0].tipo == "inicio"
    assert eventos[0].datos["limite_turnos"] == 5
    assert eventos[0].datos["turno"] == 1
    assert _texto(eventos) == "Despejas x restando 3 en ambos lados."
    assert eventos[-1].tipo == "fin"
    assert eventos[-1].datos["proveedor"] == "local"
    assert eventos[-1].datos["turnos_restantes"] == 4
    assert respaldo.llamadas == []


def test_conmuta_al_respaldo_si_el_local_falla_antes_de_responder() -> None:
    local = ProveedorFalso("local", [], falla_antes=ProveedorNoDisponible("503 saturado"))
    respaldo = ProveedorFalso("respaldo", ["Resta 3 ", "a ambos lados."])

    eventos = _recolectar(_servicio(local, respaldo), _solicitud())

    assert _texto(eventos) == "Resta 3 a ambos lados."
    assert eventos[-1].tipo == "fin"
    assert eventos[-1].datos["proveedor"] == "respaldo"


def test_conmuta_al_respaldo_si_el_local_no_entrega_primer_fragmento_a_tiempo() -> None:
    local = ProveedorFalso("local", ["tarde"], espera_s=0.5)
    respaldo = ProveedorFalso("respaldo", ["A tiempo."])

    eventos = _recolectar(
        _servicio(local, respaldo, timeout_primer_fragmento_s=0.05), _solicitud()
    )

    assert _texto(eventos) == "A tiempo."
    assert eventos[-1].datos["proveedor"] == "respaldo"


def test_falla_a_media_respuesta_avisa_interrupcion_sin_duplicar_con_respaldo() -> None:
    local = ProveedorFalso("local", ["Primero ", "luego"], falla_despues_de=1)
    respaldo = ProveedorFalso("respaldo", ["otra respuesta"])

    eventos = _recolectar(_servicio(local, respaldo), _solicitud())

    assert _texto(eventos) == "Primero "
    assert eventos[-1].tipo == "interrumpido"
    assert respaldo.llamadas == []


def test_si_local_y_respaldo_fallan_degrada_a_no_disponible() -> None:
    local = ProveedorFalso("local", [], falla_antes=ProveedorNoDisponible("caído"))
    respaldo = ProveedorFalso("respaldo", [], falla_antes=ProveedorNoDisponible("caído"))
    libro = LibroGastoEnMemoria()

    eventos = _recolectar(_servicio(local, respaldo, libro=libro), _solicitud())

    assert [e.tipo for e in eventos] == ["inicio", "no_disponible"]
    assert eventos[-1].datos["motivo"] == "falla_proveedores"
    assert "seguir estudiando" in eventos[-1].datos["mensaje"]
    # La reserva fallida no consume presupuesto
    assert libro.gastado_en_mes(AHORA) == Decimal(0)


def test_sin_proveedores_configurados_degrada_limpio() -> None:
    eventos = _recolectar(_servicio(None, None), _solicitud())

    assert [e.tipo for e in eventos] == ["inicio", "no_disponible"]
    assert eventos[-1].datos["motivo"] == "sin_proveedor"


def test_registra_el_gasto_real_del_respaldo_segun_tokens() -> None:
    libro = LibroGastoEnMemoria()
    respaldo = ProveedorFalso(
        "respaldo", ["Ok."], uso=Uso(tokens_entrada=1_000_000, tokens_salida=200_000)
    )

    _recolectar(_servicio(None, respaldo, libro=libro, tope="10"), _solicitud())

    # 1M * 0.30 + 0.2M * 2.50 = 0.30 + 0.50
    assert libro.gastado_en_mes(AHORA) == Decimal("0.80")


def test_tope_mensual_alcanzado_no_llama_al_respaldo() -> None:
    libro = LibroGastoEnMemoria()
    libro.reservar(
        proveedor="respaldo", monto_usd=Decimal(5), tope_usd=Decimal(5), ahora=AHORA
    )
    local = ProveedorFalso("local", [], falla_antes=ProveedorNoDisponible("caído"))
    respaldo = ProveedorFalso("respaldo", ["no"])

    eventos = _recolectar(_servicio(local, respaldo, libro=libro, tope="5"), _solicitud())

    assert eventos[-1].tipo == "no_disponible"
    assert eventos[-1].datos["motivo"] == "tope_mensual"
    assert respaldo.llamadas == []


def test_el_tope_reinicia_cada_mes() -> None:
    libro = LibroGastoEnMemoria()
    noviembre = datetime(2026, 11, 30, 23, 0, tzinfo=UTC)
    libro.reservar(
        proveedor="respaldo", monto_usd=Decimal(5), tope_usd=Decimal(5), ahora=noviembre
    )

    respaldo = ProveedorFalso("respaldo", ["Sí hay."])
    eventos = _recolectar(_servicio(None, respaldo, libro=libro, tope="5"), _solicitud())

    assert _texto(eventos) == "Sí hay."


def test_corta_limpio_antes_del_limite_de_100_s_del_tunel() -> None:
    class Lento(ProveedorFalso):
        async def transmitir(self, mensajes, *, max_tokens):
            yield Fragmento(texto="Inicio ")
            await asyncio.sleep(1)
            yield Fragmento(texto="nunca llega")

    eventos = _recolectar(
        _servicio(Lento("local", []), None, plazo_total_s=0.1), _solicitud()
    )

    assert _texto(eventos) == "Inicio "
    assert eventos[-1].tipo == "fin"
    assert eventos[-1].datos["truncado"] is True


def test_el_plazo_por_defecto_queda_bajo_los_100_s_de_cloudflare() -> None:
    config = ConfigMaia()
    assert config.plazo_total_s + config.timeout_primer_fragmento_s < 100


def test_limita_el_mini_hilo_a_su_numero_de_turnos() -> None:
    import pytest

    from estudiamx_api.maia.servicio import HiloAgotado

    servicio = _servicio(ProveedorFalso("local", ["x"]), None)
    solicitud = SolicitudHiloMaia(
        contexto=ContextoMaia(tipo="patron_fallo", titulo="Álgebra"), pregunta="duda"
    )
    eventos = _recolectar(servicio, solicitud)
    hilo_id = eventos[0].datos["hilo_id"]
    siguiente = solicitud.model_copy(update={"hilo_id": UUID(hilo_id)})
    _recolectar(servicio, siguiente)
    _recolectar(servicio, siguiente)
    with pytest.raises(HiloAgotado):
        _recolectar(servicio, siguiente)


def test_si_maia_no_responde_el_turno_no_se_consume() -> None:
    servicio = _servicio(None, None)  # sin proveedores: degrada a no_disponible
    solicitud = SolicitudHiloMaia(
        contexto=ContextoMaia(tipo="patron_fallo", titulo="Álgebra"), pregunta="duda"
    )
    hilo_id = _recolectar(servicio, solicitud)[0].datos["hilo_id"]
    siguiente = solicitud.model_copy(update={"hilo_id": UUID(hilo_id)})
    for _ in range(4):
        assert _recolectar(servicio, siguiente)[0].datos["turno"] == 1


def test_no_ayuda_con_reactivos_durante_un_simulacro_en_curso() -> None:
    import pytest

    from estudiamx_api.maia.servicio import ConsultaNoPermitida

    solicitud = SolicitudHiloMaia(
        contexto=ContextoMaia(tipo="reactivo", titulo="Reactivo 3", en_simulacro=True),
        pregunta="¿cuál es?",
    )
    local = ProveedorFalso("local", ["C"])
    with pytest.raises(ConsultaNoPermitida):
        _recolectar(_servicio(local, None), solicitud)
    assert local.llamadas == []


def test_el_prompt_lleva_contrato_de_voz_contexto_e_historial() -> None:
    local = ProveedorFalso("local", ["B suma en vez de restar."])
    servicio = _servicio(local, None)
    hilo_id = _recolectar(servicio, _solicitud("¿Por qué no es B?"))[0].datos["hilo_id"]

    _recolectar(servicio, _solicitud("¿Y la D?", hilo_id))

    mensajes = local.llamadas[-1]
    sistema = mensajes[0]["content"]
    assert mensajes[0]["role"] == "system"
    assert "Español de México" in sistema
    assert "¡Excelente pregunta!" in sistema  # listado como prohibido
    assert "2 a 4 líneas" in sistema
    assert "Resuelve 2x + 3 = 11" in sistema
    assert [m["role"] for m in mensajes[1:]] == ["user", "assistant", "user"]
    assert mensajes[-1]["content"] == "¿Y la D?"
