import { describe, expect, it } from 'vitest';
import {
  contextoAyudaPantalla,
  contextoEntrevistaCierre,
  contextoMaterial,
  contextoPatron,
  contextoReactivoAcierto,
  contextoReactivoRevisado,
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

  it('redacta el contexto de Reactivo indicando "No sé" sin "null" ni explicación elegida vacía', () => {
    const reactivo = {
      id: 'r-1',
      tema_id: 't-1',
      examen_referencia_nombre: 'UAM División CAD',
      estilo_etiqueta: 'Estilo UAM',
      num_incisos: 4,
      tiempo_objetivo_seg: 60,
      enunciado_md: 'Calcula $2 + 2$.',
      estimulo_tipo: 'ninguno' as const,
      estimulo_contenido: null,
      opciones: [
        { clave: 'A', texto_md: '3' },
        { clave: 'B', texto_md: '4' },
      ],
    };
    const revision = {
      intento_id: 'int-1',
      client_intento_id: 'c-1',
      ya_registrado: false,
      es_correcto: false,
      atasco_tiempo: false,
      respuesta_correcta: 'B',
      explicacion_elegida_md: '',
      explicacion_correcta_md: 'Porque $2 + 2 = 4$.',
      desarrollo_paso_a_paso_md: 'Suma dos y dos.',
      dominio_tema_actualizado: 0.3,
      entrada_error_id: 'err-1',
    };

    for (const elegida of [null, '']) {
      const ctx = contextoReactivoRevisado(reactivo, 'Aritmética', elegida, revision);
      expect(ctx.tipo).toBe('reactivo');
      expect(ctx.detalle).toContain('No sé');
      expect(ctx.detalle).toContain('Correcta: B.');
      expect(ctx.detalle).not.toContain('null');
      expect(ctx.detalle).not.toContain('Elegiste:');
      expect(ctx.detalle).not.toContain('Explicación del inciso elegido');
      expect(ctx.detalle).toContain('Explicación de la correcta: Porque $2 + 2 = 4$.');
    }

    const conOpcion = contextoReactivoRevisado(reactivo, 'Aritmética', 'A', {
      ...revision,
      explicacion_elegida_md: '3 es incorrecto.',
    });
    expect(conOpcion.detalle).toContain('Elegiste: A. Correcta: B.');
    expect(conOpcion.detalle).toContain('Explicación del inciso elegido: 3 es incorrecto.');
  });

  it('arma el contexto reactivo_acierto con el inciso acertado, opciones y desarrollo', () => {
    const reactivo = {
      id: 'r-2',
      tema_id: 't-1',
      examen_referencia_nombre: 'UAM División CAD',
      estilo_etiqueta: 'Estilo UAM',
      num_incisos: 4,
      tiempo_objetivo_seg: 60,
      enunciado_md: 'Calcula $3 + 2$.',
      estimulo_tipo: 'ninguno' as const,
      estimulo_contenido: null,
      opciones: [
        { clave: 'A', texto_md: '4' },
        { clave: 'B', texto_md: '5' },
      ],
    };
    const revision = {
      intento_id: 'int-2',
      client_intento_id: 'c-2',
      ya_registrado: false,
      es_correcto: true,
      atasco_tiempo: false,
      respuesta_correcta: 'B',
      explicacion_elegida_md: 'Correcto.',
      explicacion_correcta_md: 'Porque $3 + 2 = 5$.',
      desarrollo_paso_a_paso_md: 'Suma tres y dos.',
      dominio_tema_actualizado: 0.7,
      entrada_error_id: null,
    };

    const ctx = contextoReactivoAcierto(reactivo, 'Aritmética', ' B ', revision);
    expect(ctx.tipo).toBe('reactivo_acierto');
    expect(ctx.titulo).toBe('Aritmética');
    expect(ctx.referencia_id).toBe('r-2');
    expect(ctx.detalle).toContain('Enunciado: Calcula $3 + 2$.');
    expect(ctx.detalle).toContain('A) 4');
    expect(ctx.detalle).toContain('B) 5');
    expect(ctx.detalle).toContain('El Aspirante acertó con el inciso B (correcta: B).');
    expect(ctx.detalle).toContain('Explicación de la correcta: Porque $3 + 2 = 5$.');
    expect(ctx.detalle).toContain('Desarrollo: Suma tres y dos.');
  });
});
