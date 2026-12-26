import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { createMockApiClient } from '../test/appTestHarness';
import { CatalogoExplorer } from './CatalogoExplorer';

describe('CatalogoExplorer — guía práctica y descripción de secciones teóricas', () => {
  it('muestra la guía estructurada de Componentes prácticos, fallback sin guía y nota de Sección teórica', async () => {
    const apiClient = createMockApiClient({
      getInstituciones: vi.fn(async () => [
        {
          id: 'inst-art',
          slug: 'inst-art',
          nombre: 'Instituto de Artes',
          nombre_corto: 'ART',
          descripcion: 'Proceso por etapas.',
        },
      ]),
      getAreas: vi.fn(async () => [
        {
          id: 'area-art',
          institucion_id: 'inst-art',
          slug: 'escuela',
          nombre: 'Escuela Nacional',
          descripcion: 'Artes Visuales',
        },
      ]),
      getCarreras: vi.fn(async () => [
        {
          id: 'car-art',
          area_id: 'area-art',
          slug: 'artes-visuales',
          nombre: 'Licenciatura en Artes Visuales',
          examen_id: 'ex-art',
          nota_admision: null,
        },
      ]),
      getExamenDetalle: vi.fn(async () => ({
        id: 'ex-art',
        nombre: 'Proceso de Admisión Artes',
        institucion_nombre: 'Instituto de Artes',
        area_nombre: 'Escuela Nacional',
        carrera_nombre: 'Licenciatura en Artes Visuales',
        num_incisos: 4,
        duracion_minutos: 120,
        total_reactivos: 90,
        reglas_ponderacion: { tipo: 'etapas_eliminatorias' },
        secciones_teoricas: [
          {
            id: 'sec-1',
            nombre: 'Etapa I: Conocimientos Generales',
            orden: 1,
            descripcion: null,
            materias: [
              {
                materia_id: 'mat-1',
                materia_nombre: 'Matemáticas',
                num_reactivos: 30,
                peso_porcentaje: 33.33,
              },
            ],
          },
          {
            id: 'sec-3',
            nombre: 'Etapa III (Teórica): Historia y Teoría del Arte',
            orden: 2,
            descripcion:
              'Evalúa análisis crítico y lecturas de la convocatoria anual; no tiene banco fijo de opción múltiple.',
            materias: [
              {
                materia_id: 'mat-2',
                materia_nombre: 'Historia del Arte',
                num_reactivos: 0,
                peso_porcentaje: 0,
              },
            ],
          },
        ],
        componentes_practicos: [
          {
            id: 'cp-guia',
            nombre: 'Carpeta de trabajos',
            descripcion: 'Selección de obras recientes con ficha técnica.',
            obligatorio: true,
            guia_practica: {
              entregable: 'Carpeta con 10 obras y semblanza personal.',
              acciones_bloque: [
                'Documenta 2 obras con buena luz.',
                'Redacta su ficha técnica completa.',
              ],
              criterios_basicos: [
                'Imagen nítida y coherencia del conjunto.',
                'Semblanza concreta y personal.',
              ],
              nota_convocatoria: 'Verifica el formato de entrega en la convocatoria vigente.',
            },
          },
          {
            id: 'cp-sin-guia',
            nombre: 'Sesión complementaria',
            descripcion: 'Resumen corto sin guía estructurada.',
            obligatorio: false,
            guia_practica: null,
          },
        ],
      })),
    });

    render(<CatalogoExplorer accessToken="tok" apiClient={apiClient} />);

    // Nota de Sección teórica
    expect(
      await screen.findByText(
        'Evalúa análisis crítico y lecturas de la convocatoria anual; no tiene banco fijo de opción múltiple.',
      ),
    ).toBeInTheDocument();

    // Componente práctico con guía estructurada
    expect(screen.getByText('Selección de obras recientes con ficha técnica.')).toBeInTheDocument();
    expect(screen.getByText('Carpeta con 10 obras y semblanza personal.')).toBeInTheDocument();
    expect(screen.getByText('Documenta 2 obras con buena luz.')).toBeInTheDocument();
    expect(screen.getByText('Imagen nítida y coherencia del conjunto.')).toBeInTheDocument();
    expect(
      screen.getByText('Verifica el formato de entrega en la convocatoria vigente.'),
    ).toBeInTheDocument();

    // Componente práctico sin guía: fallback limpio a descripción
    expect(screen.getByText('Resumen corto sin guía estructurada.')).toBeInTheDocument();
  });
});
