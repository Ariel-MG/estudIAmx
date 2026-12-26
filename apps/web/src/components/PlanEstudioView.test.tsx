import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { createMockApiClient } from '../test/appTestHarness';
import { PlanEstudioView } from './PlanEstudioView';

describe('PlanEstudioView — guía práctica en Bloques de estudio', () => {
  it('muestra resumen visible y despliega entregable, acciones, criterios y nota de convocatoria al activar el control', async () => {
    const user = userEvent.setup();
    const apiClient = createMockApiClient({
      getPlan: vi.fn(async () => ({
        plan: {
          id: 'plan-1',
          estado: 'preliminar' as const,
          fecha_inicio: '2026-12-14',
          fecha_primer_examen: '2027-06-15',
          horizonte_tipo: 'largo' as const,
          fases: [],
          reparto_objetivos: {
            porcentaje_principal: 100,
            porcentaje_secundario: 0,
            materias_compartidas: [],
          },
        },
        calendario: {
          id: 'cal-1',
          semana_inicio: '2026-12-14',
          resumen_ajuste: null,
          bloques: [
            {
              id: 'b-practico-con-guia',
              fecha: '2026-12-14',
              dia_semana: 0,
              orden: 0,
              tipo: 'componente_practico' as const,
              protegido: true,
              duracion_minutos: 40,
              estado: 'planeado' as const,
              objetivo_id: null,
              materia_id: null,
              tema_id: null,
              componente_practico_id: 'cp-1',
              titulo: 'Taller práctico de dibujo y composición',
              subtitulo: 'Componente práctico protegido',
              componente_practico_descripcion:
                'Prueba práctica de observación, proporción y claroscuro.',
              guia_practica: {
                entregable: 'Ejercicios de taller en papel con estudio del natural.',
                acciones_bloque: [
                  'Calienta 5 minutos con trazos sueltos.',
                  'Trabaja al menos 3 valores tonales claros.',
                ],
                criterios_basicos: [
                  'La composición ocupa bien el formato.',
                  'Las proporciones son consistentes con el modelo.',
                ],
                nota_convocatoria: 'Confirma materiales permitidos en la convocatoria vigente.',
              },
            },
          ],
        },
      })),
    });

    render(<PlanEstudioView accessToken="tok" apiClient={apiClient} />);

    expect(
      await screen.findByText('Prueba práctica de observación, proporción y claroscuro.'),
    ).toBeInTheDocument();

    const toggle = screen.getByRole('button', { name: /qué hacer en este bloque/i });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(
      screen.queryByText('Ejercicios de taller en papel con estudio del natural.'),
    ).not.toBeInTheDocument();

    await user.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    expect(
      screen.getByText('Ejercicios de taller en papel con estudio del natural.'),
    ).toBeInTheDocument();
    expect(screen.getByText('Calienta 5 minutos con trazos sueltos.')).toBeInTheDocument();
    expect(screen.getByText('La composición ocupa bien el formato.')).toBeInTheDocument();
    expect(
      screen.getByText('Confirma materiales permitidos en la convocatoria vigente.'),
    ).toBeInTheDocument();

    await user.keyboard('{Enter}');
    await waitFor(() => {
      expect(toggle).toHaveAttribute('aria-expanded', 'false');
    });
    expect(
      screen.queryByText('Ejercicios de taller en papel con estudio del natural.'),
    ).not.toBeInTheDocument();
  });

  it('renderiza limpiamente un Componente práctico sin guia_practica ni descripción', async () => {
    const apiClient = createMockApiClient({
      getPlan: vi.fn(async () => ({
        plan: {
          id: 'plan-1',
          estado: 'preliminar' as const,
          fecha_inicio: '2026-12-14',
          fecha_primer_examen: '2027-06-15',
          horizonte_tipo: 'largo' as const,
          fases: [],
          reparto_objetivos: {
            porcentaje_principal: 100,
            porcentaje_secundario: 0,
            materias_compartidas: [],
          },
        },
        calendario: {
          id: 'cal-1',
          semana_inicio: '2026-12-14',
          resumen_ajuste: null,
          bloques: [
            {
              id: 'b-sin-guia',
              fecha: '2026-12-14',
              dia_semana: 0,
              orden: 0,
              tipo: 'componente_practico' as const,
              protegido: true,
              duracion_minutos: 40,
              estado: 'planeado' as const,
              objetivo_id: null,
              materia_id: null,
              tema_id: null,
              componente_practico_id: 'cp-2',
              titulo: 'Audición práctica',
              subtitulo: 'Componente práctico protegido',
              componente_practico_descripcion: 'Descripción corta sin guía estructurada.',
              guia_practica: null,
            },
            {
              id: 'b-vacio',
              fecha: '2026-12-14',
              dia_semana: 0,
              orden: 1,
              tipo: 'componente_practico' as const,
              protegido: true,
              duracion_minutos: 40,
              estado: 'planeado' as const,
              objetivo_id: null,
              materia_id: null,
              tema_id: null,
              componente_practico_id: 'cp-3',
              titulo: 'Sesión libre de taller',
              subtitulo: null,
              componente_practico_descripcion: null,
              guia_practica: null,
            },
          ],
        },
      })),
    });

    render(<PlanEstudioView accessToken="tok" apiClient={apiClient} />);

    expect(await screen.findByText('Descripción corta sin guía estructurada.')).toBeInTheDocument();
    expect(screen.getByText('Sesión libre de taller')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /qué hacer en este bloque/i })).not.toBeInTheDocument();
  });
});
