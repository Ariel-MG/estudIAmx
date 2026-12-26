import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CuadernoErroresView } from './CuadernoErroresView';
import { ApiClient } from '../types/auth';

function createErroresApiStub(): ApiClient {
  return {
    getErrores: vi.fn(async () => ({
      total_pendientes: 1,
      total_elegibles_repaso: 1,
      total_superadas: 0,
      entradas: [
        {
          id: 'err-1',
          reactivo_id: 'r-orig',
          reactivo_enunciado_resumen: 'Calcula 2x + 1 para x = 3.',
          tema_id: 'tema-1',
          tema_nombre: 'Álgebra',
          materia_id: 'mat-1',
          materia_nombre: 'Matemáticas',
          institucion_id: 'inst-1',
          institucion_nombre: 'UAM',
          estado: 'pendiente',
          razon: 'error_procedimiento',
          nota_breve: null,
          veces_fallado: 1,
          ultimo_fallo_at: '2026-12-20T10:00:00Z',
          elegible_repaso_at: '2026-12-21T10:00:00Z',
          es_elegible_ahora: true,
        },
      ],
    })),
    getMateriasTaxonomia: vi.fn(async () => []),
    getInstituciones: vi.fn(async () => []),
    getPatronesYReajustes: vi.fn(async () => ({
      patrones_activos: [],
      patrones_resueltos: [],
      reajustes: [],
    })),
    iniciarRepasoErrores: vi.fn(async () => ({
      total: 1,
      items: [
        {
          entrada_error_id: 'err-1',
          reactivo_original_id: 'r-orig',
          es_variacion_equivalente: true,
          reactivo: {
            id: 'r-var',
            tema_id: 'tema-1',
            examen_referencia_nombre: 'UAM División CAD',
            estilo_etiqueta: 'Estilo UAM',
            num_incisos: 4,
            tiempo_objetivo_seg: 60,
            enunciado_md: 'Calcula $2x + 3$ para $x = 2$.',
            estimulo_tipo: 'ninguno',
            estimulo_contenido: null,
            opciones: [
              { clave: 'A', texto_md: '5' },
              { clave: 'B', texto_md: '7' },
              { clave: 'C', texto_md: '8' },
              { clave: 'D', texto_md: '9' },
            ],
          },
        },
      ],
    })),
    responderRepasoError: vi.fn(async (_tok, payload) => ({
      entrada_error_id: payload.entrada_error_id,
      estado_nuevo: 'pendiente',
      superada: false,
      es_correcto: false,
      atasco_tiempo: false,
      respuesta_correcta: 'B',
      explicacion_elegida_md: '',
      explicacion_correcta_md: 'Al sustituir $x = 2$, $2(2) + 3 = 7$.',
      desarrollo_paso_a_paso_md: 'Multiplica 2 por 2 y suma 3.',
    })),
  } as unknown as ApiClient;
}

describe('CuadernoErroresView · Repaso diferido con "No sé"', () => {
  it('permite pulsar "No sé", descarta selección local, envía opcion_elegida null y resalta la correcta con su explicación', async () => {
    const user = userEvent.setup();
    const apiClient = createErroresApiStub();

    render(<CuadernoErroresView accessToken="tok" apiClient={apiClient} />);

    const startRepasoBtn = await screen.findByRole('button', { name: /Repasar pendientes \(1\)/i });
    await user.click(startRepasoBtn);

    expect(await screen.findByText('Repaso diferido')).toBeInTheDocument();

    const verificarBtn = screen.getByRole('button', { name: 'Verificar respuesta' });
    const noSeBtn = screen.getByRole('button', { name: 'No sé' });
    expect(verificarBtn).toBeDisabled();
    expect(noSeBtn).toBeEnabled();

    // Seleccionar inciso A por duda y pulsar "No sé"
    const opcionA = screen.getByRole('radio', { name: /Opción A/i });
    const opcionB = screen.getByRole('radio', { name: /Opción B/i });
    await user.click(opcionA);
    expect(opcionA).toBeChecked();

    await user.click(noSeBtn);

    expect(apiClient.responderRepasoError).toHaveBeenCalledWith(
      'tok',
      expect.objectContaining({
        entrada_error_id: 'err-1',
        reactivo_id: 'r-var',
        opcion_elegida: null,
        tiempo_activo_seg: expect.any(Number),
      }),
    );

    expect(opcionA).not.toBeChecked();
    expect(opcionA).toBeDisabled();
    expect(opcionB).toBeDisabled();
    expect(opcionB.closest('label')).toHaveClass('correct');
    expect(opcionA.closest('label')).not.toHaveClass('incorrect');

    expect(
      screen.getByText(/Sin problema: quedó registrado para repasarlo\. La respuesta correcta es B\./i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Al sustituir/)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Ver desarrollo paso a paso' }));
    expect(screen.getByText('Desarrollo paso a paso')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Finalizar repaso' }));
    expect(await screen.findByText('Sesión de repaso finalizada.')).toBeInTheDocument();
  });
});
