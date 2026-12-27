import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EnsenarMaiaView } from './EnsenarMaiaView';
import { contextoEnsenarTema } from '../services/maiaContextos';
import { ApiClient } from '../types/auth';
import { EventoMaia, MaiaStreamFn, SolicitudHiloMaia } from '../types/maia';
import { MateriaTaxonomiaCatalogo } from '../types/catalogo';
import { FichaTemaResponse } from '../types/practica';

const MATERIAS: MateriaTaxonomiaCatalogo[] = [
  {
    id: 'mat-1',
    slug: 'matematicas',
    nombre: 'Matemáticas',
    examenes_que_la_comparten: ['UNAM', 'IPN'],
    temas: [
      { id: 'tema-1', slug: 'ecuaciones-lineales', nombre: 'Ecuaciones lineales', prerrequisito_ids: [] },
      { id: 'tema-2', slug: 'factorizacion', nombre: 'Factorización', prerrequisito_ids: ['tema-1'] },
    ],
  },
  {
    id: 'mat-2',
    slug: 'historia',
    nombre: 'Historia de México',
    examenes_que_la_comparten: ['UNAM'],
    temas: [
      { id: 'tema-3', slug: 'independencia', nombre: 'Independencia', prerrequisito_ids: [] },
    ],
  },
];

const FICHA_TEMA_1: FichaTemaResponse = {
  id: 'ficha-1',
  tema_id: 'tema-1',
  tema_nombre: 'Ecuaciones lineales',
  titulo: 'Despeje de ecuaciones lineales',
  idea_central: 'Aislar la incógnita aplicando la misma operación en ambos lados.',
  desarrollo_md: 'Lo que suma pasa restando y lo que multiplica pasa dividiendo.',
  formula_latex: 'ax + b = c \\Rightarrow x = \\frac{c - b}{a}',
  ejemplo_resuelto_md: '$2x + 3 = 11 \\Rightarrow x = 4$.',
  error_tipico: 'Cambiar de lado un término sin invertir el signo.',
  palabras_aprox: 110,
};

const FICHA_TEMA_2: FichaTemaResponse = {
  id: 'ficha-2',
  tema_id: 'tema-2',
  tema_nombre: 'Factorización',
  titulo: 'Factor común y diferencia de cuadrados',
  idea_central: 'Reescribir un polinomio como producto de factores más simples.',
  desarrollo_md: 'Primero identifica el máximo factor común.',
  formula_latex: 'a^2 - b^2 = (a - b)(a + b)',
  ejemplo_resuelto_md: '$x^2 - 9 = (x - 3)(x + 3)$.',
  error_tipico: 'Olvidar comprobar el signo del término medio.',
  palabras_aprox: 95,
};

function createFakeStream(...respuestas: EventoMaia[][]) {
  const llamadas: SolicitudHiloMaia[] = [];
  let idx = 0;
  const fn: MaiaStreamFn = (_token, solicitud) => {
    llamadas.push(solicitud);
    const eventos = respuestas[Math.min(idx, respuestas.length - 1)];
    idx += 1;
    return (async function* () {
      for (const e of eventos) yield e;
    })();
  };
  return { fn, llamadas };
}

function respuestaOk(texto: string, hiloId = 'hilo-1', turno = 1, limite = 5): EventoMaia[] {
  return [
    { tipo: 'inicio', limite_turnos: limite, turno, hilo_id: hiloId },
    { tipo: 'fragmento', texto },
    { tipo: 'fin', truncado: false, turnos_restantes: Math.max(0, limite - turno) },
  ];
}

function createApiStub(overrides?: Partial<ApiClient>): ApiClient {
  return {
    getMateriasTaxonomia: vi.fn(async () => MATERIAS),
    getFichaTema: vi.fn(async (_token: string, temaId: string) => {
      if (temaId === 'tema-1') return FICHA_TEMA_1;
      if (temaId === 'tema-2') return FICHA_TEMA_2;
      throw new Error('Ficha no encontrada');
    }),
    ...overrides,
  } as unknown as ApiClient;
}

describe('contextoEnsenarTema', () => {
  it('incluye datos de la Ficha de concepto cuando está disponible', () => {
    const ctx = contextoEnsenarTema({
      temaId: 'tema-1',
      materiaNombre: 'Matemáticas',
      temaNombre: 'Ecuaciones lineales',
      ficha: FICHA_TEMA_1,
    });

    expect(ctx.tipo).toBe('ensenar_tema');
    expect(ctx.titulo).toBe('Matemáticas · Ecuaciones lineales');
    expect(ctx.referencia_id).toBe('tema-1');
    expect(ctx.detalle).toContain('Materia: Matemáticas');
    expect(ctx.detalle).toContain('Tema: Ecuaciones lineales');
    expect(ctx.detalle).toContain(FICHA_TEMA_1.idea_central);
    expect(ctx.detalle).toContain(FICHA_TEMA_1.formula_latex!);
    expect(ctx.detalle).toContain(FICHA_TEMA_1.ejemplo_resuelto_md);
    expect(ctx.detalle).toContain(FICHA_TEMA_1.error_tipico);
  });

  it('funciona sin Ficha de concepto usando solo Materia y Tema', () => {
    const ctx = contextoEnsenarTema({
      temaId: 'tema-3',
      materiaNombre: 'Historia de México',
      temaNombre: 'Independencia',
      ficha: null,
    });

    expect(ctx.tipo).toBe('ensenar_tema');
    expect(ctx.titulo).toBe('Historia de México · Independencia');
    expect(ctx.referencia_id).toBe('tema-3');
    expect(ctx.detalle).toBe('Materia: Historia de México\nTema: Independencia');
  });
});

describe('EnsenarMaiaView', () => {
  it('carga Materias y Temas, oculta la Ficha por defecto y envía contexto ensenar_tema con la Ficha', async () => {
    const user = userEvent.setup();
    const { fn, llamadas } = createFakeStream(
      respuestaOk('Bien explicado el despeje. ¿Qué pasa si multiplicas por un negativo?'),
    );
    const apiClient = createApiStub({ streamMaiaHilo: fn });

    render(<EnsenarMaiaView accessToken="tok" apiClient={apiClient} />);

    // Espera a que se cargue la taxonomía y la ficha en segundo plano
    expect(
      await screen.findByRole('button', { name: 'Ver Ficha de concepto' }),
    ).toBeInTheDocument();

    // La Ficha de concepto NO está abierta por defecto (recuerdo activo)
    expect(screen.queryByText(FICHA_TEMA_1.idea_central)).not.toBeInTheDocument();

    // El panel de MaIA vive abierto de inicio y sin botón de cerrar
    expect(screen.queryByRole('button', { name: /cerrar mini-hilo/i })).not.toBeInTheDocument();
    const campo = screen.getByLabelText('Tu explicación del Tema');
    await user.type(campo, 'Para resolver despejas la x aplicando lo mismo en ambos lados.');
    await user.click(screen.getByRole('button', { name: 'Enviar explicación' }));

    expect(
      await screen.findByText('Bien explicado el despeje. ¿Qué pasa si multiplicas por un negativo?'),
    ).toBeInTheDocument();

    expect(llamadas).toHaveLength(1);
    expect(llamadas[0].contexto.tipo).toBe('ensenar_tema');
    expect(llamadas[0].contexto.referencia_id).toBe('tema-1');
    expect(llamadas[0].contexto.detalle).toContain(FICHA_TEMA_1.idea_central);
    expect(llamadas[0].contexto.detalle).toContain(FICHA_TEMA_1.error_tipico);
  });

  it('permite cambiar de Tema y reiniciar la explicación en un hilo limpio', async () => {
    const user = userEvent.setup();
    const { fn, llamadas } = createFakeStream(
      respuestaOk('Respuesta 1 sobre factorización.', 'hilo-fact-1', 1),
      respuestaOk('Respuesta nueva tras reiniciar.', 'hilo-fact-2', 1),
    );
    const apiClient = createApiStub({ streamMaiaHilo: fn });

    render(<EnsenarMaiaView accessToken="tok" apiClient={apiClient} />);

    const temaSelect = await screen.findByLabelText('Tema');
    await waitFor(() => expect(temaSelect).toHaveValue('tema-1'));

    await user.selectOptions(temaSelect, 'tema-2');
    await waitFor(() => expect(apiClient.getFichaTema).toHaveBeenCalledWith('tok', 'tema-2'));
    expect(await screen.findByText('Matemáticas · Factorización')).toBeInTheDocument();

    await user.type(
      screen.getByLabelText('Tu explicación del Tema'),
      'Factorizar es escribir una suma como multiplicación.',
    );
    await user.click(screen.getByRole('button', { name: 'Enviar explicación' }));
    expect(await screen.findByText('Respuesta 1 sobre factorización.')).toBeInTheDocument();
    expect(llamadas[0].contexto.referencia_id).toBe('tema-2');

    // Reiniciar abre un mini-hilo limpio (sin hilo_id previo) sobre el mismo Tema
    await user.click(screen.getByRole('button', { name: 'Reiniciar explicación' }));
    expect(screen.queryByText('Respuesta 1 sobre factorización.')).not.toBeInTheDocument();

    await user.type(
      screen.getByLabelText('Tu explicación del Tema'),
      'Segundo intento explicando diferencia de cuadrados.',
    );
    await user.click(screen.getByRole('button', { name: 'Enviar explicación' }));
    expect(await screen.findByText('Respuesta nueva tras reiniciar.')).toBeInTheDocument();

    expect(llamadas[1].hilo_id).toBeUndefined();
    expect(llamadas[1].contexto.referencia_id).toBe('tema-2');
  });

  it('permite abrir y ocultar la Ficha de concepto bajo demanda', async () => {
    const user = userEvent.setup();
    const { fn } = createFakeStream(respuestaOk('Ok'));
    const apiClient = createApiStub({ streamMaiaHilo: fn });

    render(<EnsenarMaiaView accessToken="tok" apiClient={apiClient} />);

    const toggleBtn = await screen.findByRole('button', { name: 'Ver Ficha de concepto' });
    expect(toggleBtn).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText(FICHA_TEMA_1.idea_central)).not.toBeInTheDocument();

    await user.click(toggleBtn);
    expect(screen.getByRole('button', { name: 'Ocultar Ficha' })).toHaveAttribute(
      'aria-expanded',
      'true',
    );
    expect(screen.getByText(FICHA_TEMA_1.idea_central)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Ocultar Ficha' }));
    expect(screen.queryByText(FICHA_TEMA_1.idea_central)).not.toBeInTheDocument();
  });

  it('sigue funcionando sin error bloqueante si getFichaTema falla', async () => {
    const user = userEvent.setup();
    const { fn, llamadas } = createFakeStream(
      respuestaOk('Buen resumen de la Independencia. ¿Qué detonó la conspiración de Querétaro?'),
    );
    const apiClient = createApiStub({
      getFichaTema: vi.fn(async () => {
        throw new Error('404 Not Found');
      }),
      streamMaiaHilo: fn,
    });

    render(<EnsenarMaiaView accessToken="tok" apiClient={apiClient} />);

    const materiaSelect = await screen.findByLabelText('Materia');
    await waitFor(() => expect(materiaSelect).toHaveValue('mat-1'));

    await user.selectOptions(materiaSelect, 'mat-2');
    expect(await screen.findByText('Historia de México · Independencia')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Ver Ficha de concepto' })).not.toBeInTheDocument();

    await user.type(
      screen.getByLabelText('Tu explicación del Tema'),
      'Inició en 1810 con el levantamiento de Hidalgo.',
    );
    await user.click(screen.getByRole('button', { name: 'Enviar explicación' }));

    expect(
      await screen.findByText(
        'Buen resumen de la Independencia. ¿Qué detonó la conspiración de Querétaro?',
      ),
    ).toBeInTheDocument();
    expect(llamadas[0].contexto.tipo).toBe('ensenar_tema');
    expect(llamadas[0].contexto.detalle).toBe('Materia: Historia de México\nTema: Independencia');
  });

  it('muestra aviso sobrio cuando streamMaiaHilo no está configurado', async () => {
    const apiClient = createApiStub({ streamMaiaHilo: undefined });

    render(<EnsenarMaiaView accessToken="tok" apiClient={apiClient} />);

    expect(await screen.findByText(/MaIA no está disponible en este momento/i)).toBeInTheDocument();
    expect(screen.queryByLabelText('Tu explicación del Tema')).not.toBeInTheDocument();
  });
});
