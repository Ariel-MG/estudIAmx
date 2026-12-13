import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DIAGNOSTICO_STORAGE_KEY, DiagnosticoView } from './DiagnosticoView';
import { ApiClient } from '../types/auth';

function createDiagnosticoApiStub(): ApiClient {
  return {
    getDiagnosticoResumen: vi.fn(async () => ({
      materias: [
        {
          materia_id: 'mat-mat',
          materia_nombre: 'Matemáticas',
          examenes_que_la_comparten: ['UNAM Área 4'],
          estado: 'pendiente',
          reactivos_disponibles: 2,
          dominio_promedio: null,
          ultimo_bloque_id: null,
        },
      ],
      reportes_objetivos: [],
      puntos_control: [],
    })),
    iniciarDiagnosticoMateria: vi.fn(async () => ({
      diagnostico_bloque_id: 'db-unmount',
      materia_id: 'mat-mat',
      materia_nombre: 'Matemáticas',
      reactivos: [
        {
          id: 'r-1',
          tema_id: 'tema-1',
          tema_nombre: 'Aritmética básica',
          examen_referencia_nombre: 'UNAM Área 4',
          num_incisos: 4,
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
      ],
    })),
    completarDiagnosticoBloque: vi.fn(),
  } as unknown as ApiClient;
}

describe('DiagnosticoView · contrato de Modo Foco', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('sale limpiamente de Modo Foco cuando el componente se desmonta durante un mini-bloque activo', async () => {
    const user = userEvent.setup();
    const onFocusChange = vi.fn();
    const apiClient = createDiagnosticoApiStub();

    const { unmount } = render(
      <DiagnosticoView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={onFocusChange}
      />,
    );

    const startBtn = await screen.findByRole('button', { name: 'Iniciar bloque' });
    await user.click(startBtn);

    expect(await screen.findByText('1 de 1')).toBeInTheDocument();
    expect(onFocusChange).toHaveBeenLastCalledWith(true);

    unmount();

    expect(onFocusChange).toHaveBeenLastCalledWith(false);
    expect(apiClient.completarDiagnosticoBloque).not.toHaveBeenCalled();
    expect(localStorage.getItem(DIAGNOSTICO_STORAGE_KEY)).not.toBeNull();
  });
});
