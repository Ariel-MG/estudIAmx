import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ReactivoOpciones } from './ReactivoOpciones';

const OPCIONES = [
  { clave: 'A', texto_md: 'x = 3' },
  { clave: 'B', texto_md: 'x = 4' },
];

describe('ReactivoOpciones', () => {
  it('names each radio with its visible letter and option text, not a bare letter', () => {
    render(
      <ReactivoOpciones name="r1" legendId="leg" opciones={OPCIONES} seleccion={null} onSeleccionar={() => {}} />,
    );

    const radio = screen.getByRole('radio', { name: /Opción B.*x = 4/ });
    expect(radio).not.toHaveAttribute('aria-label');
    expect(screen.getAllByRole('radio')).toHaveLength(2);
  });

  it('reports the chosen key and marks graded states', async () => {
    const onSeleccionar = vi.fn();
    const { rerender } = render(
      <ReactivoOpciones name="r1" legendId="leg" opciones={OPCIONES} seleccion={null} onSeleccionar={onSeleccionar} />,
    );
    await userEvent.setup().click(screen.getByRole('radio', { name: /Opción A/ }));
    expect(onSeleccionar).toHaveBeenCalledWith('A');

    rerender(
      <ReactivoOpciones
        name="r1"
        legendId="leg"
        opciones={OPCIONES}
        seleccion="A"
        onSeleccionar={onSeleccionar}
        estadoDe={(clave) => (clave === 'A' ? 'incorrect' : '')}
        deshabilitado
      />,
    );
    expect(screen.getByRole('radio', { name: /Opción A/ }).closest('label')).toHaveClass('incorrect');
    expect(screen.getByRole('radio', { name: /Opción B/ })).toBeDisabled();
  });
});
