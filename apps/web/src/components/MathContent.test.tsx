import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SafeCuratedImage } from './MathContent';

const TALUD_TABLERO_SVG =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 140"><rect x="40" y="30" width="240" height="40" fill="none" stroke="currentColor" stroke-width="2"/><polygon points="20,120 60,70 260,70 300,120" fill="none" stroke="currentColor" stroke-width="2"/><text x="160" y="55" text-anchor="middle">Tablero</text><text x="160" y="102" text-anchor="middle">Talud</text></svg>';

describe('SafeCuratedImage', () => {
  it('renderiza un <svg> inline dentro de <figure class="stimulus-box"> con aria-label', () => {
    const { container } = render(
      <SafeCuratedImage
        src={`  ${TALUD_TABLERO_SVG}  `}
        alt="Lámina de perfil arquitectónico talud-tablero"
      />,
    );

    const figure = container.querySelector('figure.stimulus-box');
    expect(figure).not.toBeNull();
    expect(figure).toHaveAttribute('aria-label', 'Lámina de perfil arquitectónico talud-tablero');

    const svg = figure?.querySelector('.stimulus-svg svg');
    expect(svg).not.toBeNull();
    expect(svg?.getAttribute('viewBox')).toBe('0 0 320 140');
    expect(screen.getByText('Tablero')).toBeInTheDocument();
    expect(screen.getByText('Talud')).toBeInTheDocument();
  });

  it('sanitiza <script> y atributos onload/onclick cuando recibe un <svg> malicioso', () => {
    const maliciousSvg =
      '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)" viewBox="0 0 100 100"><script>alert(2)</script><rect width="100" height="100" onclick="alert(3)" /><a href="javascript:alert(4)"><text x="10" y="20">OK</text></a></svg>';

    const { container } = render(
      <SafeCuratedImage src={maliciousSvg} alt="Estímulo sanitizado" />,
    );

    const svg = container.querySelector('figure.stimulus-box .stimulus-svg svg');
    expect(svg).not.toBeNull();
    expect(svg?.getAttribute('onload')).toBeNull();
    expect(container.querySelector('script')).toBeNull();
    expect(container.querySelector('rect')?.getAttribute('onclick')).toBeNull();
    expect(container.querySelector('a')?.getAttribute('href')).toBeNull();
    expect(screen.getByText('OK')).toBeInTheDocument();
  });

  it('renderiza URLs seguras (https:// y rutas relativas /) como <img>', () => {
    const { rerender } = render(
      <SafeCuratedImage src="https://cdn.ejemplo.mx/lamina.webp" alt="Lámina remota" />,
    );

    const remoteImg = screen.getByRole('img', { name: 'Lámina remota' });
    expect(remoteImg).toHaveAttribute('src', 'https://cdn.ejemplo.mx/lamina.webp');
    expect(remoteImg).toHaveClass('stimulus-img');
    expect(remoteImg.closest('figure.stimulus-box')).not.toBeNull();

    rerender(<SafeCuratedImage src="/ruta.png" alt="Lámina local" />);
    const localImg = screen.getByRole('img', { name: 'Lámina local' });
    expect(localImg).toHaveAttribute('src', '/ruta.png');
    expect(localImg).toHaveClass('stimulus-img');
  });

  it('devuelve vacío (null) para esquemas peligrosos o cadenas no permitidas', () => {
    const { container, rerender } = render(
      <SafeCuratedImage src="javascript:alert(1)" alt="Peligroso JS" />,
    );
    expect(container.firstChild).toBeNull();

    rerender(
      <SafeCuratedImage src="data:text/html,<script>alert(1)</script>" alt="Peligroso data" />,
    );
    expect(container.firstChild).toBeNull();

    rerender(<SafeCuratedImage src="ftp://ejemplo.mx/img.png" alt="Esquema no soportado" />);
    expect(container.firstChild).toBeNull();
  });
});
