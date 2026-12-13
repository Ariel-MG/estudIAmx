"""Material personal privado: cada ruta usa el `sub` del JWT; nunca un id de Aspirante del
cliente. Un material ajeno responde 404, igual que uno inexistente."""

from __future__ import annotations

import contextlib
from typing import Annotated
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from estudiamx_api.auth import AuthenticatedClaims
from estudiamx_api.dependencies import get_repository, get_whitelisted_claims
from estudiamx_api.maia.servicio import MaiaService
from estudiamx_api.maia.sse import serializar_eventos
from estudiamx_api.material.almacen import ErrorAlmacen
from estudiamx_api.material.modelos import Material
from estudiamx_api.material.servicio import (
    MaterialInvalido,
    MaterialNoEncontrado,
    MaterialNoListo,
    MaterialService,
)
from estudiamx_api.repository import AspiranteRepository
from estudiamx_api.routers.comun import SSE_HEADERS, get_maia_service, get_material_service
from estudiamx_api.routers.maia import abrir_turno
from estudiamx_api.schemas import (
    MaterialPersonalListaResponse,
    MaterialPersonalOut,
    SolicitudHiloMaia,
    SolicitudHiloMaterial,
)

router = APIRouter(tags=["material-personal"])


def _no_encontrado() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Material personal no encontrado."
    )


def _material_out(material: Material) -> MaterialPersonalOut:
    return MaterialPersonalOut(
        id=material.id,
        nombre_archivo=material.nombre_archivo,
        tamano_bytes=material.tamano_bytes,
        estado=material.estado,
        paginas=material.paginas,
        fragmentos=material.fragmentos,
        error=material.error,
        creado_at=material.creado_at,
        procesado_at=material.procesado_at,
    )


@router.get(
    "/api/v1/material-personal",
    response_model=MaterialPersonalListaResponse,
    tags=["material-personal"],
)
def listar_material(
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    servicio_mat: Annotated[MaterialService, Depends(get_material_service)],
) -> MaterialPersonalListaResponse:
    servicio = servicio_mat
    return MaterialPersonalListaResponse(
        materiales=[_material_out(m) for m in servicio.listar(claims.sub)],
        max_materiales=servicio.config.max_materiales,
        max_mb=servicio.config.max_bytes // (1024 * 1024),
    )


@router.post(
    "/api/v1/material-personal",
    response_model=MaterialPersonalOut,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["material-personal"],
)
async def subir_material(
    request: Request,
    nombre: str,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    servicio_mat: Annotated[MaterialService, Depends(get_material_service)],
    repo: Annotated[AspiranteRepository, Depends(get_repository)],
) -> MaterialPersonalOut:
    servicio = servicio_mat
    limite = servicio.config.max_bytes
    demasiado_grande = HTTPException(
        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        detail=f"El PDF supera el límite de {limite // (1024 * 1024)} MB.",
    )
    declarado = request.headers.get("content-length")
    if declarado and declarado.isdigit() and int(declarado) > limite:
        raise demasiado_grande
    cuerpo = bytearray()
    async for parte in request.stream():
        cuerpo += parte
        if len(cuerpo) > limite:
            raise demasiado_grande
    # El material referencia al Aspirante (FK): garantiza su registro antes de guardar.
    await run_in_threadpool(
        repo.get_or_create_aspirante,
        aspirante_id=claims.sub,
        email=claims.email,
        default_nombre=claims.nombre_sugerido,
    )
    try:
        material = await run_in_threadpool(
            servicio.subir,
            claims.sub,
            nombre_archivo=nombre,
            contenido=bytes(cuerpo),
            tipo=request.headers.get("content-type", ""),
        )
    except MaterialInvalido as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except ErrorAlmacen as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No pudimos guardar el PDF. Intenta de nuevo en un momento.",
        ) from exc
    return _material_out(material)


@router.get(
    "/api/v1/material-personal/{material_id}",
    response_model=MaterialPersonalOut,
    tags=["material-personal"],
)
def obtener_material(
    material_id: UUID,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    servicio_mat: Annotated[MaterialService, Depends(get_material_service)],
) -> MaterialPersonalOut:
    try:
        return _material_out(servicio_mat.obtener(claims.sub, material_id))
    except MaterialNoEncontrado as exc:
        raise _no_encontrado() from exc


@router.delete(
    "/api/v1/material-personal/{material_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["material-personal"],
)
def eliminar_material(
    material_id: UUID,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    servicio_mat: Annotated[MaterialService, Depends(get_material_service)],
    maia: Annotated[MaiaService, Depends(get_maia_service)],
) -> None:
    try:
        servicio_mat.eliminar(claims.sub, material_id)
        # Los mini-hilos sobre ese PDF contienen su texto privado: se borran con él.
        with contextlib.suppress(psycopg.Error, OSError):
            maia.hilos.olvidar_referencia(claims.sub, "material_personal", str(material_id))
    except MaterialNoEncontrado as exc:
        raise _no_encontrado() from exc
    except ErrorAlmacen as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No pudimos borrar el archivo. Intenta de nuevo; no se borró nada.",
        ) from exc


@router.post("/api/v1/material-personal/{material_id}/maia", tags=["material-personal"])
def consultar_material_maia(
    material_id: UUID,
    payload: SolicitudHiloMaterial,
    claims: Annotated[AuthenticatedClaims, Depends(get_whitelisted_claims)],
    servicio_mat: Annotated[MaterialService, Depends(get_material_service)],
    maia: Annotated[MaiaService, Depends(get_maia_service)],
) -> StreamingResponse:
    try:
        material, _ = servicio_mat.contexto_consulta(claims.sub, material_id, payload.pregunta)
    except MaterialNoEncontrado as exc:
        raise _no_encontrado() from exc
    except MaterialNoListo as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    solicitud = SolicitudHiloMaia(
        contexto={
            "tipo": "material_personal",
            "titulo": material.nombre_archivo[:160],
            "referencia_id": str(material.id),
        },
        hilo_id=payload.hilo_id,
        pregunta=payload.pregunta,
    )
    reservado = abrir_turno(maia, claims.sub, solicitud)
    # La búsqueda usa las preguntas previas del hilo guardadas en servidor.
    consulta = " ".join(
        [*(t.texto for t in reservado.historial if t.rol == "aspirante"), payload.pregunta]
    )
    try:
        _, fragmentos = servicio_mat.contexto_consulta(claims.sub, material_id, consulta)
    except (MaterialNoEncontrado, MaterialNoListo) as exc:
        maia.hilos.liberar_turno(claims.sub, reservado.hilo_id)
        raise _no_encontrado() from exc
    documento = "\n\n".join(f"[p. {f.pagina}] {f.texto}" for f in fragmentos)
    return StreamingResponse(
        serializar_eventos(maia.responder(claims.sub, solicitud, reservado, documento=documento)),
        media_type="text/event-stream",
        headers=SSE_HEADERS,
    )
