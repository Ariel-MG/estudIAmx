import { describe, expect, it, vi } from 'vitest';
import { createApiClient } from './apiClient';
import { ApiError } from '../types/auth';

describe('createApiClient', () => {
  it('fetches /api/v1/me with Bearer token and returns AspirantePerfil', async () => {
    const profile = {
      aspirante_id: 'asp-1',
      email: 'mafer@estudiamx.test',
      nombre: 'Mafer',
      tema_preferido: 'claro' as const,
      rol: 'aspirante',
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(profile), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const client = createApiClient('http://localhost:8000/', fetchMock);
    const result = await client.getMe('tok-123');

    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/v1/me', {
      method: 'GET',
      headers: { Authorization: 'Bearer tok-123' },
    });
    expect(result).toEqual(profile);
  });

  it('throws ApiError with status 403 when email is not whitelisted', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Correo fuera de la lista blanca' }), {
        status: 403,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const client = createApiClient('http://localhost:8000', fetchMock);
    await expect(client.getMe('tok-403')).rejects.toMatchObject({
      name: 'ApiError',
      status: 403,
      detail: 'Correo fuera de la lista blanca',
    } satisfies Partial<ApiError>);
  });

  it('sends PATCH /api/v1/me with tema_preferido', async () => {
    const updated = {
      aspirante_id: 'asp-1',
      email: 'mafer@estudiamx.test',
      nombre: 'Mafer',
      tema_preferido: 'oscuro' as const,
      rol: 'aspirante',
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(updated), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const client = createApiClient('http://localhost:8000', fetchMock);
    const result = await client.updateTheme('tok-123', 'oscuro');

    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/v1/me', {
      method: 'PATCH',
      headers: {
        Authorization: 'Bearer tok-123',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ tema_preferido: 'oscuro' }),
    });
    expect(result.tema_preferido).toBe('oscuro');
  });

  it('fetches catalog endpoints with Bearer token', async () => {
    const fetchMock = vi.fn().mockImplementation(async (url: string) => {
      if (url.endsWith('/api/v1/catalogo/instituciones')) {
        return new Response(JSON.stringify([{ id: 'inst-1', slug: 'unam', nombre: 'UNAM', nombre_corto: 'UNAM', descripcion: 'Desc' }]), { status: 200 });
      }
      if (url.endsWith('/api/v1/catalogo/instituciones/inst-1/areas')) {
        return new Response(JSON.stringify([{ id: 'area-1', institucion_id: 'inst-1', slug: 'area-4', nombre: 'Área 4', descripcion: 'Artes' }]), { status: 200 });
      }
      if (url.endsWith('/api/v1/catalogo/areas/area-1/carreras')) {
        return new Response(JSON.stringify([{ id: 'car-1', area_id: 'area-1', slug: 'diseno', nombre: 'Diseño Industrial', examen_id: 'ex-1', nota_admision: null }]), { status: 200 });
      }
      if (url.endsWith('/api/v1/catalogo/carreras/car-1/examen')) {
        return new Response(JSON.stringify({ id: 'ex-1', nombre: 'UNAM Área 4', institucion_nombre: 'UNAM', area_nombre: 'Área 4', carrera_nombre: 'Diseño Industrial', num_incisos: 4, duracion_minutos: 180, total_reactivos: 120, reglas_ponderacion: { tipo: 'aciertos_directos', peso_examen: 1 }, secciones_teoricas: [], componentes_practicos: [] }), { status: 200 });
      }
      if (url.endsWith('/api/v1/catalogo/materias')) {
        return new Response(JSON.stringify([{ id: 'mat-1', slug: 'matematicas', nombre: 'Matemáticas', examenes_que_la_comparten: ['UNAM Área 4'], temas: [] }]), { status: 200 });
      }
      return new Response(null, { status: 404 });
    });

    const client = createApiClient('http://localhost:8000', fetchMock);
    const instituciones = await client.getInstituciones('tok-cat');
    const areas = await client.getAreas('tok-cat', instituciones[0].id);
    const carreras = await client.getCarreras('tok-cat', areas[0].id);
    const examen = await client.getExamenDetalle('tok-cat', carreras[0].id);
    const materias = await client.getMateriasTaxonomia('tok-cat');

    expect(instituciones[0].nombre_corto).toBe('UNAM');
    expect(areas[0].nombre).toBe('Área 4');
    expect(carreras[0].nombre).toBe('Diseño Industrial');
    expect(examen.total_reactivos).toBe(120);
    expect(materias[0].examenes_que_la_comparten).toEqual(['UNAM Área 4']);
  });

  it('fetches and saves /api/v1/entrevista with Bearer token', async () => {
    const mockEntrevista = {
      completada: false,
      cuota_practica_semanal_min: 0,
      promedio_bachillerato: null,
      contexto_abierto: null,
      tiene_componentes_practicos: false,
      objetivos: [],
      disponibilidad: [],
      autopercepcion: [],
    };
    const fetchMock = vi.fn().mockImplementation(async (_url: string, init?: RequestInit) => {
      if (init?.method === 'GET') {
        return new Response(JSON.stringify(mockEntrevista), { status: 200 });
      }
      return new Response(JSON.stringify({ ...mockEntrevista, completada: true }), { status: 200 });
    });

    const client = createApiClient('http://localhost:8000', fetchMock);
    const loaded = await client.getEntrevista('tok-ent');
    expect(loaded.completada).toBe(false);

    const saved = await client.saveEntrevista('tok-ent', {
      cuota_practica_semanal_min: 120,
      promedio_bachillerato: 8.7,
      contexto_abierto: 'Turnos en cafetería',
      objetivos: [{ carrera_id: 'car-1', prioridad: 'principal' }],
      disponibilidad: [{ dia_semana: 0, tipo_ranura: 'corta', duracion_minutos: 25, cantidad_ranuras: 1 }],
      autopercepcion: [{ materia_id: 'mat-1', nivel: 'regular' }],
    });
    expect(saved.completada).toBe(true);
    expect(fetchMock).toHaveBeenLastCalledWith('http://localhost:8000/api/v1/entrevista', {
      method: 'PUT',
      headers: {
        Authorization: 'Bearer tok-ent',
        'Content-Type': 'application/json',
      },
      body: expect.stringContaining('"promedio_bachillerato":8.7'),
    });
  });

  it('fetches and regenerates /api/v1/plan with Bearer token', async () => {
    const mockPlan = {
      plan: {
        id: 'plan-1',
        estado: 'preliminar',
        fecha_inicio: '2026-12-14',
        fecha_primer_examen: '2027-06-15',
        horizonte_tipo: 'largo',
        fases: [],
        reparto_objetivos: {
          porcentaje_principal: 75,
          porcentaje_secundario: 25,
          materias_compartidas: [],
        },
      },
      calendario: {
        id: 'cal-1',
        semana_inicio: '2026-12-14',
        resumen_ajuste: null,
        bloques: [],
      },
    };
    const fetchMock = vi.fn().mockImplementation(async () => {
      return new Response(JSON.stringify(mockPlan), { status: 200 });
    });

    const client = createApiClient('http://localhost:8000', fetchMock);
    const loaded = await client.getPlan('tok-plan');
    expect(loaded.plan.id).toBe('plan-1');
    expect(fetchMock).toHaveBeenCalledWith('http://localhost:8000/api/v1/plan', {
      method: 'GET',
      headers: { Authorization: 'Bearer tok-plan' },
    });

    const regen = await client.regenerarPlan('tok-plan');
    expect(regen.calendario.id).toBe('cal-1');
    expect(fetchMock).toHaveBeenLastCalledWith('http://localhost:8000/api/v1/plan/regenerar', {
      method: 'POST',
      headers: { Authorization: 'Bearer tok-plan' },
    });
  });

  it('calls calendar interaction and diagnostico endpoints with Bearer token', async () => {
    const fetchMock = vi.fn().mockImplementation(async () => {
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });

    const client = createApiClient('http://localhost:8000', fetchMock);
    await client.moverBloque('tok', 'b-1', { fecha_destino: '2026-12-15', dia_semana_destino: 1 });
    await client.completarBloque('tok', 'b-1', { duracion_real_minutos: 40 });
    await client.registrarSesionLibre('tok', { tema_id: 't-1', duracion_real_minutos: 25 });
    await client.aplicarAntiDeuda('tok', '2026-12-20');
    await client.recalcularTrasPausa('tok', '2026-12-20');
    await client.presentarObjetivo('tok', 'obj-1');
    await client.getDiagnosticoResumen('tok');
    await client.iniciarDiagnosticoMateria('tok', 'mat-1');
    await client.completarDiagnosticoBloque('tok', 'db-1', [
      { reactivo_id: 'r-1', saltado: true, tiempo_seg: 5 },
    ]);
    await client.crearPuntoControl('tok', { objetivo_id: 'obj-1', fecha_programada: '2027-01-20' });
    await client.resolverPuntoControl('tok', 'pc-1', 'reasignar_horas');

    expect(fetchMock).toHaveBeenCalledTimes(11);
    expect(fetchMock).toHaveBeenLastCalledWith(
      'http://localhost:8000/api/v1/puntos-control/pc-1/resolver',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ decision: 'reasignar_horas' }),
      }),
    );
  });

  it('calls practica focus, ficha, sync and quarantine endpoints with Bearer token', async () => {
    const fetchMock = vi.fn().mockImplementation(async () => {
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });

    const client = createApiClient('http://localhost:8000', fetchMock);
    await client.getFichaTema('tok', 'tema-1');
    await client.iniciarPractica('tok', { tema_id: 'tema-1', bloque_id: 'b-1' });
    await client.registrarIntentoPractica('tok', 'ps-1', {
      client_intento_id: 'ci-1',
      reactivo_id: 'r-1',
      opcion_elegida: 'B',
      tiempo_activo_seg: 20,
    });
    await client.sincronizarIntentosPractica('tok', [
      {
        practica_sesion_id: 'ps-1',
        client_intento_id: 'ci-1',
        reactivo_id: 'r-1',
        opcion_elegida: 'B',
        tiempo_activo_seg: 20,
      },
    ]);
    await client.cerrarPractica('tok', 'ps-1', true);
    await client.reportarReactivo('tok', 'r-1', 'Falta signo');

    expect(fetchMock).toHaveBeenCalledTimes(6);
    expect(fetchMock).toHaveBeenLastCalledWith(
      'http://localhost:8000/api/v1/reactivos/r-1/reportar',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ motivo: 'Falta signo' }),
      }),
    );
  });

  it('calls cuaderno de errores endpoints with Bearer token and filters', async () => {
    const fetchMock = vi.fn().mockImplementation(async () => {
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });

    const client = createApiClient('http://localhost:8000', fetchMock);
    await client.getErrores('tok', { estado: 'pendiente', razon: 'error_lectura' });
    await client.actualizarEntradaError('tok', 'err-1', {
      razon: 'error_procedimiento',
      nota_breve: 'Revisar signo',
    });
    await client.iniciarRepasoErrores('tok', 8);
    await client.responderRepasoError('tok', {
      entrada_error_id: 'err-1',
      reactivo_id: 'r-var',
      client_intento_id: 'ci-rep',
      opcion_elegida: 'B',
      tiempo_activo_seg: 25,
    });

    expect(fetchMock).toHaveBeenCalledTimes(4);
    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      'http://localhost:8000/api/v1/errores?razon=error_lectura&estado=pendiente',
      { method: 'GET', headers: { Authorization: 'Bearer tok' } },
    );
    expect(fetchMock).toHaveBeenLastCalledWith(
      'http://localhost:8000/api/v1/errores/repaso/responder',
      expect.objectContaining({
        method: 'POST',
        body: expect.stringContaining('"entrada_error_id":"err-1"'),
      }),
    );
  });

  it('calls simulacro and patrones/reajustes endpoints with Bearer token', async () => {
    const fetchMock = vi.fn().mockImplementation(async () => {
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });

    const client = createApiClient('http://localhost:8000', fetchMock);
    await client.listarSimulacros('tok');
    await client.iniciarSimulacro('tok', { objetivo_id: 'obj-1' });
    await client.guardarProgresoSimulacro('tok', 'sim-1', {
      respuestas: { r1: 'A' },
      banderas_revision: ['r1'],
    });
    await client.finalizarSimulacro('tok', 'sim-1', {
      respuestas: { r1: 'A' },
      corte_por_tiempo: false,
    });
    await client.getPatronesYReajustes('tok');
    await client.ejecutarMicroAjusteSemanal('tok');
    await client.proponerRevisionEstructural('tok');
    await client.confirmarRevisionEstructural('tok', 'reaj-1', true);

    expect(fetchMock).toHaveBeenCalledTimes(8);
    expect(fetchMock).toHaveBeenLastCalledWith(
      'http://localhost:8000/api/v1/plan/revision-estructural/reaj-1/confirmar',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ confirmar: true }),
      }),
    );
  });

  it('lists, uploads (raw PDF body) and deletes Material personal with Bearer token', async () => {
    const lista = { materiales: [], max_materiales: 20, max_mb: 20 };
    const creado = { id: 'm1', nombre_archivo: 'guía 1.pdf', estado: 'procesando' };
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify(lista), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(creado), { status: 202 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    const client = createApiClient('http://api.test', fetchMock);
    const archivo = new File(['%PDF-1.4'], 'guía 1.pdf', { type: 'application/pdf' });

    await expect(client.listarMaterial!('tok')).resolves.toEqual(lista);
    await expect(client.subirMaterial!('tok', archivo)).resolves.toEqual(creado);
    await expect(client.eliminarMaterial!('tok', 'm1')).resolves.toBeUndefined();

    expect(fetchMock.mock.calls[0][0]).toBe('http://api.test/api/v1/material-personal');
    const [urlSubida, initSubida] = fetchMock.mock.calls[1];
    expect(urlSubida).toBe('http://api.test/api/v1/material-personal?nombre=gu%C3%ADa%201.pdf');
    expect(initSubida.method).toBe('POST');
    expect(initSubida.body).toBe(archivo);
    expect(initSubida.headers).toMatchObject({
      Authorization: 'Bearer tok',
      'Content-Type': 'application/pdf',
    });
    expect(fetchMock.mock.calls[2]).toEqual([
      'http://api.test/api/v1/material-personal/m1',
      expect.objectContaining({ method: 'DELETE' }),
    ]);
  });

  it('surfaces the API detail when an upload is rejected', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ detail: 'El PDF supera el límite de 20 MB.' }), {
          status: 413,
        }),
      );
    const client = createApiClient('http://api.test', fetchMock);
    const archivo = new File(['%PDF'], 'g.pdf', { type: 'application/pdf' });
    await expect(client.subirMaterial!('tok', archivo)).rejects.toMatchObject({
      status: 413,
      detail: 'El PDF supera el límite de 20 MB.',
    });
  });
});
