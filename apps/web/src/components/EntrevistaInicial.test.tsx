import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { createMockApiClient } from '../test/appTestHarness';
import { EntrevistaInicial } from './EntrevistaInicial';

describe('EntrevistaInicial — resumen de Componentes prácticos en paso 2', () => {
  it('muestra la lista compacta de Componentes prácticos al recargar una entrevista existente', async () => {
    const user = userEvent.setup();
    const apiClient = createMockApiClient({
      getEntrevista: vi.fn(async () => ({
        completada: true,
        cuota_practica_semanal_min: 120,
        promedio_bachillerato: null,
        contexto_abierto: null,
        tiene_componentes_practicos: true,
        componentes_practicos: [
          {
            id: 'cp-1',
            nombre: 'Carpeta de trabajos',
            descripcion: 'Selección de obras recientes con ficha técnica.',
            obligatorio: true,
          },
          {
            id: 'cp-2',
            nombre: 'Taller práctico de dibujo',
            descripcion: 'Observación del natural, proporción y claroscuro.',
            obligatorio: true,
          },
        ],
        objetivos: [
          {
            id: 'obj-1',
            carrera_id: 'car-inbal-av',
            carrera_nombre: 'Artes Visuales (INBAL)',
            institucion_nombre: 'INBAL',
            area_nombre: 'ENPEG La Esmeralda',
            prioridad: 'principal' as const,
            estado: 'activo' as const,
            ventana_inicio: '2027-06-01',
            ventana_fin: '2027-07-15',
            fecha_examen_estimada: '2027-06-15',
            componentes_practicos: [
              {
                id: 'cp-1',
                nombre: 'Carpeta de trabajos',
                descripcion: 'Selección de obras recientes con ficha técnica.',
                obligatorio: true,
              },
              {
                id: 'cp-2',
                nombre: 'Taller práctico de dibujo',
                descripcion: 'Observación del natural, proporción y claroscuro.',
                obligatorio: true,
              },
            ],
          },
        ],
        disponibilidad: [],
        autopercepcion: [],
      })),
    });

    render(
      <EntrevistaInicial
        mode="edit"
        accessToken="tok"
        apiClient={apiClient}
        onSaved={vi.fn()}
      />,
    );

    await user.click(await screen.findByRole('button', { name: /continuar a disponibilidad/i }));

    expect(screen.getByText('Carpeta de trabajos')).toBeInTheDocument();
    expect(screen.getByText('Selección de obras recientes con ficha técnica.')).toBeInTheDocument();
    expect(screen.getByText('Taller práctico de dibujo')).toBeInTheDocument();
    expect(screen.getByText('Observación del natural, proporción y claroscuro.')).toBeInTheDocument();
  });

  it('muestra los Componentes prácticos al agregar el objetivo en paso 1 antes de guardar y los oculta al quitarlo', async () => {
    const user = userEvent.setup();
    const apiClient = createMockApiClient();

    render(
      <EntrevistaInicial
        mode="onboarding"
        accessToken="tok"
        apiClient={apiClient}
        onSaved={vi.fn()}
      />,
    );

    // Agregar primero UNAM (sin prácticos)
    await user.selectOptions(await screen.findByLabelText(/^Institución$/i), 'inst-unam');
    await user.selectOptions(await screen.findByLabelText(/^Área \/ División$/i), 'area-4');
    await user.selectOptions(await screen.findByLabelText(/^Carrera$/i), 'car-unam-di');
    await user.click(screen.getByRole('button', { name: /agregar objetivo/i }));

    // Agregar INBAL (con prácticos) sin guardar todavía
    await user.selectOptions(screen.getByLabelText(/^Institución$/i), 'inst-inbal');
    await user.selectOptions(await screen.findByLabelText(/^Área \/ División$/i), 'area-esmeralda');
    await user.selectOptions(await screen.findByLabelText(/^Carrera$/i), 'car-inbal-av');
    await user.click(screen.getByRole('button', { name: /agregar objetivo/i }));

    await user.click(screen.getByRole('button', { name: /continuar a disponibilidad/i }));

    expect(screen.getByText('Taller práctico de dibujo')).toBeInTheDocument();
    expect(
      screen.getByText('Evaluación presencial de composición y trazo.'),
    ).toBeInTheDocument();

    // Regresar al paso 1 y quitar el objetivo con prácticos
    await user.click(screen.getByRole('button', { name: /^Anterior$/i }));
    await user.click(screen.getByRole('button', { name: /quitar artes visuales/i }));
    await user.click(screen.getByRole('button', { name: /continuar a disponibilidad/i }));

    expect(screen.queryByText('Taller práctico de dibujo')).not.toBeInTheDocument();
    expect(
      screen.queryByText('Evaluación presencial de composición y trazo.'),
    ).not.toBeInTheDocument();
  });
});
