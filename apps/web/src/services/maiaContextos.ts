import type { ReporteObjetivoDiagnostico, DiagnosticoMateriaResumen } from '../types/diagnostico';
import { etiquetaRazon } from '../types/errores';
import type { ContextoMaia } from '../types/maia';
import type { PatronFalloItem } from '../types/patrones';
import type { PracticaReactivo, RegistrarIntentoResponse } from '../types/practica';
import type { FichaConceptoItem } from '../types/reactivo';

/**
 * Constructores del contexto que se envía a MaIA. Cada mini-hilo se ancla a un objeto concreto
 * (DESIGN.md §6.1); armar el contexto aquí evita que cada vista lo improvise con otro vocabulario.
 */

const lineas = (...partes: Array<string | null | undefined | false>): string =>
  partes.filter(Boolean).join('\n');

const porcentaje = (valor: number | null | undefined): string | null =>
  valor === null || valor === undefined ? null : `${Math.round(valor * 100)}%`;

export function contextoAyudaPantalla(vista: {
  destino: string;
  id: string;
  titulo: string;
  subtitulo: string;
  resumen: string;
  detalles: string[];
}): ContextoMaia {
  return {
    tipo: 'ayuda_pantalla',
    titulo: vista.titulo,
    referencia_id: vista.id,
    detalle: lineas(
      `Destino: ${vista.destino}`,
      `Pantalla: ${vista.titulo}. ${vista.subtitulo}`,
      vista.resumen,
      ...vista.detalles,
    ),
  };
}

export function contextoEntrevistaCierre(respuestaAbierta: string): ContextoMaia {
  return {
    tipo: 'entrevista_cierre',
    titulo: 'Cierre de la Entrevista inicial',
    detalle: `Respuesta abierta del Aspirante: ${respuestaAbierta.trim()}`,
  };
}

export function contextoTema(ficha: FichaConceptoItem): ContextoMaia {
  return {
    tipo: 'tema',
    titulo: ficha.titulo,
    referencia_id: ficha.id,
    detalle: lineas(
      `Idea central: ${ficha.idea_central}`,
      ficha.formula_latex && `Fórmula: ${ficha.formula_latex}`,
      `Ejemplo resuelto: ${ficha.ejemplo_resuelto_md}`,
      `Error típico: ${ficha.error_tipico}`,
    ),
  };
}

export function contextoMaterial(material: { id: string; nombre_archivo: string }): ContextoMaia {
  return {
    tipo: 'material_personal',
    titulo: material.nombre_archivo,
    referencia_id: material.id,
  };
}

export function contextoPatron(patron: PatronFalloItem): ContextoMaia {
  return {
    tipo: 'patron_fallo',
    titulo: patron.tema_nombre ?? patron.materia_nombre ?? 'Patrón de fallo',
    referencia_id: patron.id,
    detalle: lineas(
      `Materia: ${patron.materia_nombre ?? 'sin dato'}`,
      `Tema: ${patron.tema_nombre ?? 'toda la Materia'}`,
      `Razón: ${etiquetaRazon(patron.razon)}`,
      `Entradas de error: ${patron.conteo_errores}`,
      `Intervención del motor: ${patron.intervencion_texto}`,
    ),
  };
}

export function contextoReactivoRevisado(
  reactivo: PracticaReactivo,
  titulo: string,
  elegida: string | null,
  revision: RegistrarIntentoResponse,
): ContextoMaia {
  const claveElegida = elegida?.trim() ? elegida.trim() : null;
  const explicacionElegida = revision.explicacion_elegida_md.trim();
  return {
    tipo: 'reactivo',
    titulo,
    referencia_id: reactivo.id,
    detalle: lineas(
      `Enunciado: ${reactivo.enunciado_md}`,
      ...reactivo.opciones.map((o) => `${o.clave}) ${o.texto_md}`),
      claveElegida
        ? `Elegiste: ${claveElegida}. Correcta: ${revision.respuesta_correcta}.`
        : `El Aspirante indicó "No sé". Correcta: ${revision.respuesta_correcta}.`,
      claveElegida &&
        explicacionElegida &&
        `Explicación del inciso elegido: ${revision.explicacion_elegida_md}`,
      `Explicación de la correcta: ${revision.explicacion_correcta_md}`,
      `Desarrollo: ${revision.desarrollo_paso_a_paso_md}`,
    ),
  };
}

export function contextoReactivoAcierto(
  reactivo: PracticaReactivo,
  titulo: string,
  elegida: string,
  revision: RegistrarIntentoResponse,
): ContextoMaia {
  return {
    tipo: 'reactivo_acierto',
    titulo,
    referencia_id: reactivo.id,
    detalle: lineas(
      `Enunciado: ${reactivo.enunciado_md}`,
      ...reactivo.opciones.map((o) => `${o.clave}) ${o.texto_md}`),
      `El Aspirante acertó con el inciso ${elegida.trim()} (correcta: ${revision.respuesta_correcta}).`,
      `Explicación de la correcta: ${revision.explicacion_correcta_md}`,
      `Desarrollo: ${revision.desarrollo_paso_a_paso_md}`,
    ),
  };
}

export function contextoEnsenarTema(params: {
  temaId: string;
  materiaNombre: string;
  temaNombre: string;
  ficha?: FichaConceptoItem | null;
}): ContextoMaia {
  const { temaId, materiaNombre, temaNombre, ficha } = params;
  return {
    tipo: 'ensenar_tema',
    titulo: `${materiaNombre} · ${temaNombre}`,
    referencia_id: temaId,
    detalle: lineas(
      `Materia: ${materiaNombre}`,
      `Tema: ${temaNombre}`,
      ficha && `Idea central (Ficha de concepto): ${ficha.idea_central}`,
      ficha?.formula_latex && `Fórmula clave: ${ficha.formula_latex}`,
      ficha && `Ejemplo resuelto: ${ficha.ejemplo_resuelto_md}`,
      ficha && `Error típico de examen: ${ficha.error_tipico}`,
    ),
  };
}

export function contextoPuntoControl(
  reporte: ReporteObjetivoDiagnostico,
  materias: DiagnosticoMateriaResumen[],
): ContextoMaia {
  return {
    tipo: 'punto_control',
    titulo: `${reporte.institucion_nombre} · ${reporte.carrera_nombre}`,
    referencia_id: reporte.punto_control?.id ?? reporte.objetivo_id,
    detalle: lineas(
      `Reporte honesto: ${reporte.resumen_honesto}`,
      `Dominio promedio: ${porcentaje(reporte.dominio_promedio) ?? 'sin datos suficientes'}`,
      `Brecha crítica: ${reporte.brecha_critica ? 'sí' : 'no'}`,
      `Semanas restantes al examen: ${reporte.semanas_restantes}`,
      reporte.punto_control &&
        `Punto de control: ${reporte.punto_control.estado}, programado ${reporte.punto_control.fecha_programada}`,
      ...materias.map(
        (m) => `${m.materia_nombre}: ${porcentaje(m.dominio_promedio) ?? 'sin datos'}`,
      ),
    ),
  };
}
