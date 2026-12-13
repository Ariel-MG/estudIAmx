import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SimulacroView } from './SimulacroView';
import { ApiClient } from '../types/auth';

function createSimulacroApiStub(expiraOffsetMs = 120 * 60_000): ApiClient {
  return {
    getEntrevista: vi.fn(async () => ({
      completada: true,
      cuota_practica_semanal_min: 120,
      promedio_bachillerato: 8.5,
      contexto_abierto: null,
      tiene_componentes_practicos: false,
      objetivos: [
        {
          id: 'obj-1',
          carrera_id: 'car-1',
          carrera_nombre: 'Diseño Industrial',
          institucion_nombre: 'UAM',
          area_nombre: 'División CAD',
          prioridad: 'principal',
          estado: 'activo',
          ventana_inicio: null,
          ventana_fin: null,
          fecha_examen_estimada: null,
        },
      ],
      disponibilidad: [],
      autopercepcion: [],
    })),
    listarSimulacros: vi.fn(async () => []),
      iniciarSimulacro: vi.fn(async () => {
        const startNow = Date.now();
        return {
          simulacro_id: 'sim-unmount',
          examen_id: 'ex-1',
          examen_nombre: 'División CAD',
          institucion_nombre: 'UAM',
          num_incisos: 4,
          duracion_oficial_min: 120,
          total_reactivos: 2,
          iniciado_at: new Date(startNow).toISOString(),
          expira_at: new Date(startNow + expiraOffsetMs).toISOString(),
          reactivos: [
            {
              id: 'sim-r1',
              orden: 1,
              tema_id: 'tema-1',
              materia_id: 'mat-1',
              materia_nombre: 'Matemáticas',
              enunciado_md: 'Calcula $2 + 2$.',
              estimulo_tipo: 'ninguno',
              estimulo_contenido: null,
              opciones: [
                { clave: 'A', texto_md: '3' },
                { clave: 'B', texto_md: '4' },
                { clave: 'C', texto_md: '5' },
                { clave: 'D', texto_md: '6' },
              ],
            },
            {
              id: 'sim-r2',
              orden: 2,
              tema_id: 'tema-1',
              materia_id: 'mat-1',
              materia_nombre: 'Matemáticas',
              enunciado_md: 'Calcula $3 + 3$.',
              estimulo_tipo: 'ninguno',
              estimulo_contenido: null,
              opciones: [
                { clave: 'A', texto_md: '5' },
                { clave: 'B', texto_md: '6' },
                { clave: 'C', texto_md: '7' },
                { clave: 'D', texto_md: '8' },
              ],
            },
          ],
          frescura_resumen: { nunca_vistos: 2, variaciones: 0, reutilizados: 0 },
        };
      }),
    guardarProgresoSimulacro: vi.fn(async () => ({ ok: true })),
    finalizarSimulacro: vi.fn(async () => ({
      simulacro_id: 'sim-unmount',
      estado: 'corte_automatico',
      aciertos: 0,
      total_reactivos: 2,
      porcentaje_aciertos: 0,
      puntaje_ponderado: null,
      detalle_ponderacion: null,
      pausas_emergencia: [{ motivo: 'Pausa y salida de Foco' }],
      desglose_materias: [],
      errores_enviados_cuaderno: 2,
    })),
  } as unknown as ApiClient;
}

describe('SimulacroView · contrato de Modo Foco', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('sale limpiamente de Modo Foco cuando el componente se desmonta durante un Simulacro activo', async () => {
    const user = userEvent.setup();
    const onFocusChange = vi.fn();
    const apiClient = createSimulacroApiStub();

    const { unmount } = render(
      <SimulacroView accessToken="tok" apiClient={apiClient} onFocusChange={onFocusChange} />,
    );

    const startBtn = await screen.findByRole('button', { name: 'Iniciar Simulacro completo' });
    await user.click(startBtn);

    expect(await screen.findByLabelText('Tiempo restante')).toBeInTheDocument();
    expect(onFocusChange).toHaveBeenLastCalledWith(true);

    unmount();

    expect(onFocusChange).toHaveBeenLastCalledWith(false);
    expect(apiClient.finalizarSimulacro).not.toHaveBeenCalled();
    expect(localStorage.getItem('estudiamx:simulacro_active')).not.toBeNull();
  });

  it('mantiene el reloj oficial corriendo en vivo en Sesión en pausa y corta por tiempo si expira_at vence en pausa', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      vi.setSystemTime(new Date('2026-12-13T12:00:00.000Z'));
      const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
      const onFocusChange = vi.fn();
      const apiClient = createSimulacroApiStub(10_000);

      render(
        <SimulacroView accessToken="tok" apiClient={apiClient} onFocusChange={onFocusChange} />,
      );

      await user.click(await screen.findByRole('button', { name: 'Iniciar Simulacro completo' }));
      expect((await screen.findByLabelText('Tiempo restante')).textContent).toMatch(/^00:00:(09|10)$/);

      await user.click(screen.getByRole('button', { name: 'Pausar y salir de Foco' }));
      await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));

      expect(await screen.findByRole('heading', { name: 'Sesión en pausa' })).toBeInTheDocument();
      const timer = screen.getByLabelText('Tiempo restante');

      await act(async () => {
        await vi.advanceTimersByTimeAsync(3_000);
      });
      expect(timer.textContent).toMatch(/^00:00:0[67]$/);

      await act(async () => {
        await vi.advanceTimersByTimeAsync(8_000);
      });

      expect(apiClient.finalizarSimulacro).toHaveBeenCalledWith('tok', 'sim-unmount', {
        respuestas: {},
        corte_por_tiempo: true,
      });
      expect(await screen.findByRole('heading', { name: 'Resumen del Simulacro' })).toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });

  it('usa terminología canónica de Simulacro en las guardas de pausa y finalización', async () => {
    const user = userEvent.setup();
    const apiClient = createSimulacroApiStub();

    render(<SimulacroView accessToken="tok" apiClient={apiClient} onFocusChange={vi.fn()} />);

    await user.click(await screen.findByRole('button', { name: 'Iniciar Simulacro completo' }));
    await user.click(await screen.findByRole('button', { name: 'Pausar y salir de Foco' }));

    expect(
      screen.getByText(
        'El reloj oficial del Simulacro (expira_at) sigue corriendo mientras estés fuera de Modo Foco.',
      ),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Pausar y salir' }));
    await user.click(await screen.findByRole('button', { name: 'Finalizar Simulacro' }));

    expect(
      screen.getByText(/Al finalizar, se enviarán tus respuestas guardadas y se calificará el Simulacro\./),
    ).toBeInTheDocument();
  });
});
