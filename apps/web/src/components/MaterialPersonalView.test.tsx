import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MaterialPersonalView } from './MaterialPersonalView';
import { ApiClient, ApiError } from '../types/auth';
import { EventoMaia } from '../types/maia';
import { MaterialPersonal, MaterialPersonalLista, SolicitudHiloMaterial } from '../types/material';

function material(parcial: Partial<MaterialPersonal>): MaterialPersonal {
  return {
    id: 'm1',
    nombre_archivo: 'Guía UNAM biología.pdf',
    tamano_bytes: 2_516_582,
    estado: 'listo',
    paginas: 84,
    fragmentos: 120,
    error: null,
    creado_at: '2026-12-13T10:00:00Z',
    procesado_at: '2026-12-13T10:00:20Z',
    ...parcial,
  };
}

function lista(materiales: MaterialPersonal[]): MaterialPersonalLista {
  return { materiales, max_materiales: 20, max_mb: 20 };
}

function fakeApi(overrides: Partial<ApiClient> = {}) {
  return {
    listarMaterial: vi.fn().mockResolvedValue(lista([])),
    subirMaterial: vi.fn(),
    eliminarMaterial: vi.fn().mockResolvedValue(undefined),
    ...overrides,
  } as unknown as ApiClient;
}

function pdf(nombre: string) {
  return new File(['%PDF-1.4'], nombre, { type: 'application/pdf' });
}

describe('MaterialPersonalView', () => {
  it('lists each private PDF with its processing state as text, not only color', async () => {
    const api = fakeApi({
      listarMaterial: vi.fn().mockResolvedValue(
        lista([
          material({ id: 'a', nombre_archivo: 'apuntes.pdf', estado: 'procesando', paginas: null }),
          material({ id: 'b', nombre_archivo: 'guia.pdf' }),
          material({
            id: 'c',
            nombre_archivo: 'escaneo.pdf',
            estado: 'error',
            error: 'No encontramos texto seleccionable en este PDF.',
          }),
        ]),
      ),
    });
    render(<MaterialPersonalView accessToken="tok" apiClient={api} />);

    const filas = await screen.findAllByRole('listitem');
    expect(filas).toHaveLength(3);
    expect(within(filas[0]).getByText('Procesando')).toBeInTheDocument();
    expect(within(filas[1]).getByText('Listo')).toBeInTheDocument();
    expect(within(filas[1]).getByText(/84 páginas/)).toBeInTheDocument();
    expect(within(filas[2]).getByText('Error')).toBeInTheDocument();
    expect(within(filas[2]).getByText(/texto seleccionable/)).toBeInTheDocument();
    expect(screen.getByText(/solo tú puedes verlos/i)).toBeInTheDocument();
  });

  it('shows a specific empty state with the upload action', async () => {
    render(<MaterialPersonalView accessToken="tok" apiClient={fakeApi()} />);
    expect(await screen.findByText(/aún no subes ningún pdf/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/subir pdf/i)).toHaveAttribute('accept', 'application/pdf,.pdf');
  });

  it('uploads several PDFs, one request each, and shows them as Procesando at once', async () => {
    const subir = vi
      .fn()
      .mockImplementation((_t: string, archivo: File) =>
        Promise.resolve(
          material({ id: archivo.name, nombre_archivo: archivo.name, estado: 'procesando', paginas: null }),
        ),
      );
    const api = fakeApi({ subirMaterial: subir });
    const user = userEvent.setup();
    render(<MaterialPersonalView accessToken="tok" apiClient={api} pollMs={60_000} />);
    await screen.findByText(/aún no subes/i);

    await user.upload(screen.getByLabelText(/subir pdf/i), [pdf('uno.pdf'), pdf('dos.pdf')]);

    await waitFor(() => expect(subir).toHaveBeenCalledTimes(2));
    expect(await screen.findByText('uno.pdf')).toBeInTheDocument();
    expect(screen.getByText('dos.pdf')).toBeInTheDocument();
    expect(screen.getAllByText('Procesando')).toHaveLength(2);
  });

  it('rejects non-PDF files before uploading and explains why', async () => {
    const subir = vi.fn();
    const user = userEvent.setup({ applyAccept: false });
    render(<MaterialPersonalView accessToken="tok" apiClient={fakeApi({ subirMaterial: subir })} />);
    await screen.findByText(/aún no subes/i);

    await user.upload(
      screen.getByLabelText(/subir pdf/i),
      new File(['hola'], 'notas.docx', { type: 'application/msword' }),
    );

    expect(await screen.findByText(/notas\.docx no es un PDF/i)).toBeInTheDocument();
    expect(subir).not.toHaveBeenCalled();
  });

  it('shows the server reason when an upload is refused', async () => {
    const subir = vi.fn().mockRejectedValue(new ApiError(413, 'El PDF supera el límite de 20 MB.'));
    const user = userEvent.setup();
    render(<MaterialPersonalView accessToken="tok" apiClient={fakeApi({ subirMaterial: subir })} />);
    await screen.findByText(/aún no subes/i);

    await user.upload(screen.getByLabelText(/subir pdf/i), pdf('enorme.pdf'));

    expect(await screen.findByText(/enorme\.pdf: El PDF supera el límite de 20 MB\./)).toBeInTheDocument();
  });

  it('refreshes the list while something is processing, without blocking the view', async () => {
    const listar = vi
      .fn()
      .mockResolvedValueOnce(lista([material({ estado: 'procesando', paginas: null })]))
      .mockResolvedValue(lista([material({ estado: 'listo' })]));
    render(<MaterialPersonalView accessToken="tok" apiClient={fakeApi({ listarMaterial: listar })} pollMs={10} />);

    expect(await screen.findByText('Procesando')).toBeInTheDocument();
    expect(await screen.findByText('Listo')).toBeInTheDocument();
    expect(await screen.findByText(/listo para consultar/i)).toBeInTheDocument();
  });

  it('asks for confirmation before deleting and removes file and index on confirm', async () => {
    const eliminar = vi.fn().mockResolvedValue(undefined);
    const api = fakeApi({
      listarMaterial: vi.fn().mockResolvedValue(lista([material({})])),
      eliminarMaterial: eliminar,
    });
    const user = userEvent.setup();
    render(<MaterialPersonalView accessToken="tok" apiClient={api} />);

    await user.click(await screen.findByRole('button', { name: /borrar guía unam biología\.pdf/i }));
    expect(eliminar).not.toHaveBeenCalled();
    expect(screen.getByText(/se borran el archivo y todo su índice/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /conservar/i }));
    expect(screen.queryByText(/se borran el archivo/i)).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /borrar guía unam biología\.pdf/i }));
    await user.click(screen.getByRole('button', { name: /borrar definitivamente/i }));

    await waitFor(() => expect(eliminar).toHaveBeenCalledWith('tok', 'm1'));
    expect(await screen.findByText(/aún no subes/i)).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/se borró guía unam biología\.pdf/i);
  });

  it('keeps the PDF listed and explains when deletion fails', async () => {
    const api = fakeApi({
      listarMaterial: vi.fn().mockResolvedValue(lista([material({})])),
      eliminarMaterial: vi
        .fn()
        .mockRejectedValue(new ApiError(503, 'No pudimos borrar el archivo. Intenta de nuevo; no se borró nada.')),
    });
    const user = userEvent.setup();
    render(<MaterialPersonalView accessToken="tok" apiClient={api} />);

    await user.click(await screen.findByRole('button', { name: /borrar guía/i }));
    await user.click(screen.getByRole('button', { name: /borrar definitivamente/i }));

    expect(await screen.findByText(/no se borró nada/i)).toBeInTheDocument();
    expect(screen.getByText('Guía UNAM biología.pdf')).toBeInTheDocument();
  });

  it('offers a MaIA mini-thread only for ready PDFs and sends it to that PDF', async () => {
    const llamadas: Array<[string, SolicitudHiloMaterial]> = [];
    const stream = (_t: string, id: string, solicitud: SolicitudHiloMaterial) => {
      llamadas.push([id, solicitud]);
      const eventos: EventoMaia[] = [
        { tipo: 'inicio', limite_turnos: 5, turno: 1, hilo_id: 'hilo-pdf' },
        { tipo: 'fragmento', texto: 'Ocurre en los cloroplastos (p. 12).' },
        { tipo: 'fin', truncado: false, turnos_restantes: 4 },
      ];
      return (async function* () {
        for (const e of eventos) yield e;
      })();
    };
    const api = fakeApi({
      listarMaterial: vi.fn().mockResolvedValue(
        lista([
          material({ id: 'listo-1' }),
          material({ id: 'proc-1', nombre_archivo: 'apuntes.pdf', estado: 'procesando', paginas: null }),
        ]),
      ),
      streamMaiaMaterial: stream,
    });
    const user = userEvent.setup();
    render(<MaterialPersonalView accessToken="tok" apiClient={api} pollMs={60_000} />);

    const disparadores = await screen.findAllByRole('button', { name: /consultar este pdf con maia/i });
    expect(disparadores).toHaveLength(1);

    await user.click(disparadores[0]);
    await user.type(screen.getByLabelText(/tu duda sobre este pdf/i), '¿Dónde ocurre la fotosíntesis?');
    await user.click(screen.getByRole('button', { name: /^preguntar$/i }));

    expect(await screen.findByText('Ocurre en los cloroplastos (p. 12).')).toBeInTheDocument();
    expect(llamadas).toEqual([['listo-1', { pregunta: '¿Dónde ocurre la fotosíntesis?' }]]);
  });

  it('shows a recoverable error when the list cannot load', async () => {
    const listar = vi
      .fn()
      .mockRejectedValueOnce(new ApiError(503, 'Servicio no disponible'))
      .mockResolvedValue(lista([material({})]));
    const user = userEvent.setup();
    render(<MaterialPersonalView accessToken="tok" apiClient={fakeApi({ listarMaterial: listar })} />);

    await user.click(await screen.findByRole('button', { name: /reintentar/i }));
    expect(await screen.findByText('Guía UNAM biología.pdf')).toBeInTheDocument();
  });
});
