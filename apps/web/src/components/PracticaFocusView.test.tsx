import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { PracticaFocusView } from './PracticaFocusView';
import { ApiClient } from '../types/auth';

function createPracticaApiStub(): ApiClient {
  return {
    getMateriasTaxonomia: vi.fn(async () => [
      {
        id: 'mat-1',
        nombre: 'Matemáticas',
        temas: [{ id: 'tema-1', nombre: 'Aritmética básica', orden: 1, prerrequisitos: [] }],
      },
    ]),
    iniciarPractica: vi.fn(async () => ({
      practica_sesion_id: 'ps-unmount',
      tema_id: 'tema-1',
      tema_nombre: 'Aritmética básica',
      bloque_id: null,
      ficha_disponible: false,
      reactivos: [
        {
          id: 'r-1',
          tema_id: 'tema-1',
          examen_referencia_nombre: 'UAM División CAD',
          estilo_etiqueta: 'Estilo UAM',
          num_incisos: 4,
          tiempo_objetivo_seg: 60,
          enunciado_md: 'Calcula $1 + 1$.',
          estimulo_tipo: 'ninguno',
          estimulo_contenido: null,
          opciones: [
            { clave: 'A', texto_md: '1' },
            { clave: 'B', texto_md: '2' },
            { clave: 'C', texto_md: '3' },
            { clave: 'D', texto_md: '4' },
          ],
        },
      ],
    })),
    cerrarPractica: vi.fn(),
  } as unknown as ApiClient;
}

describe('PracticaFocusView · contrato de Modo Foco', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('sale limpiamente de Modo Foco cuando el componente se desmonta durante una sesión activa', async () => {
    const user = userEvent.setup();
    const onFocusChange = vi.fn();
    const apiClient = createPracticaApiStub();

    const { unmount } = render(
      <PracticaFocusView
        accessToken="tok"
        apiClient={apiClient}
        onFocusChange={onFocusChange}
      />,
    );

    const startBtn = await screen.findByRole('button', { name: 'Iniciar práctica en modo foco' });
    await screen.findByRole('option', { name: 'Matemáticas · Aritmética básica' });
    await user.click(startBtn);

    expect(await screen.findByText('Estilo UAM')).toBeInTheDocument();
    expect(onFocusChange).toHaveBeenLastCalledWith(true);

    unmount();

    expect(onFocusChange).toHaveBeenLastCalledWith(false);
    expect(apiClient.cerrarPractica).not.toHaveBeenCalled();
    expect(localStorage.getItem('estudiamx:practica_active_session')).not.toBeNull();
  });
});
