import { describe, expect, it } from 'vitest';
import {
  contextoAyudaPantalla,
  contextoEntrevistaCierre,
  contextoMaterial,
  contextoPatron,
  contextoTema,
} from './maiaContextos';

describe('constructores de contexto de MaIA', () => {
  it('ancla la ayuda de pantalla a la vista con sus datos', () => {
    expect(
      contextoAyudaPantalla({
        destino: 'Plan de estudio',
        id: 'plan-resumen',
        titulo: 'Resumen',
        subtitulo: 'Tu semana',
        resumen: 'Bloques de la semana',
        detalles: ['Uno'],
      }),
    ).toEqual({
      tipo: 'ayuda_pantalla',
      titulo: 'Resumen',
      referencia_id: 'plan-resumen',
      detalle: 'Destino: Plan de estudio\nPantalla: Resumen. Tu semana\nBloques de la semana\nUno',
    });
  });

  it('resume un Patrón de fallo con vocabulario del glosario', () => {
    const ctx = contextoPatron({
      id: 'p1',
      tema_id: 't1',
      tema_nombre: 'Álgebra',
      materia_id: 'm1',
      materia_nombre: 'Matemáticas',
      razon: 'error_lectura',
      alcance: 'tema_razon',
      estado: 'activo',
      conteo_errores: 3,
      intervencion_tipo: 'micro_recordatorio_lectura',
      intervencion_texto: 'Subraya qué pide.',
      practicas_exitosas_consecutivas: 0,
      detectado_at: '2026-12-01',
      resuelto_at: null,
    });
    expect(ctx.tipo).toBe('patron_fallo');
    expect(ctx.titulo).toBe('Álgebra');
    expect(ctx.detalle).toContain('Entradas de error: 3');
    expect(ctx.detalle).toContain('Razón: Error de lectura / trampa');
  });

  it('omite campos vacíos de la Ficha de concepto y arma Entrevista y Material', () => {
    const tema = contextoTema({
      id: 'f1',
      titulo: 'Pendiente',
      idea_central: 'm = Δy/Δx',
      desarrollo_md: '',
      formula_latex: null,
      ejemplo_resuelto_md: 'Ej',
      error_tipico: 'Invertir',
    });
    expect(tema.detalle).not.toContain('Fórmula');
    expect(contextoEntrevistaCierre('  Trabajo en las tardes ').detalle).toBe(
      'Respuesta abierta del Aspirante: Trabajo en las tardes',
    );
    expect(contextoMaterial({ id: 'm1', nombre_archivo: 'guia.pdf' })).toEqual({
      tipo: 'material_personal',
      titulo: 'guia.pdf',
      referencia_id: 'm1',
    });
  });
});
