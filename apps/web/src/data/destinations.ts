export type DestinationId = 'plan' | 'practica' | 'errores' | 'material';

export interface MasterItem {
  id: string;
  title: string;
  subtitle: string;
  statusLabel: string;
  statusKind: 'planned' | 'done' | 'pending' | 'omitted';
  summary: string;
  details: string[];
}

export interface DestinationConfig {
  id: DestinationId;
  label: string;
  shortLabel: string;
  heading: string;
  description: string;
  items: MasterItem[];
}

export const DESTINATIONS: DestinationConfig[] = [
  {
    id: 'plan',
    label: 'Plan de estudio',
    shortLabel: 'Plan',
    heading: 'Plan de estudio',
    description: 'Calendario semanal y bloques de estudio organizados por prioridad y fase.',
    items: [
      {
        id: 'plan-resumen',
        title: 'Plan y calendario',
        subtitle: 'Fases · Calendario semanal',
        statusLabel: 'Activo',
        statusKind: 'planned',
        summary:
          'Tu ruta de preparación en Fases y los Bloques de estudio de esta semana.',
        details: [],
      },
      {
        id: 'plan-catalogo',
        title: 'Catálogo académico',
        subtitle: 'UNAM · IPN · UAM · INBAL',
        statusLabel: 'Disponible',
        statusKind: 'done',
        summary:
          'Explora las Instituciones, Áreas / Divisiones, Carreras, Exámenes de admisión y la taxonomía compartida de Materias y Temas.',
        details: [],
      },
      {
        id: 'plan-entrevista',
        title: 'Entrevista inicial',
        subtitle: 'Objetivos y disponibilidad',
        statusLabel: 'Pendiente',
        statusKind: 'pending',
        summary:
          'Configura tus Objetivos de admisión (Principal y Secundario), disponibilidad semanal y sesiones de Componentes prácticos.',
        details: [
          'Podrás editar tus horarios y prioridades en cualquier momento sin reiniciar tu avance.',
        ],
      },
    ],
  },
  {
    id: 'practica',
    label: 'Práctica',
    shortLabel: 'Práctica',
    heading: 'Práctica',
    description: 'Sesiones focalizadas de Reactivos por Materia y Tema canónico.',
    items: [
      {
        id: 'practica-diagnostico',
        title: 'Diagnóstico por Materia',
        subtitle: 'Mini-bloques de 10–15 min',
        statusLabel: 'Planeado',
        statusKind: 'planned',
        summary:
          'Calibra tu Dominio de tema inicial con bloques breves y sin cronómetro visible.',
        details: [
          'Los Intentos de Diagnóstico no se envían al Cuaderno de errores.',
          'Puedes estudiar con tu Plan de estudio preliminar mientras completas las Materias troncales.',
        ],
      },
      {
        id: 'practica-libre',
        title: 'Sesión de estudio focalizada',
        subtitle: 'Reactivos · Ficha de concepto',
        statusLabel: 'Planeado',
        statusKind: 'planned',
        summary:
          'Resuelve Reactivos con explicación verificada por inciso y consulta de Ficha de concepto.',
        details: [
          'Conserva el formato nativo de cada Institución (4 incisos en UNAM/IPN, 5 incisos en UAM).',
        ],
      },
      {
        id: 'practica-simulacro',
        title: 'Simulacro por Institución',
        subtitle: 'Cronometrado · Formato oficial',
        statusLabel: 'Planeado',
        statusKind: 'planned',
        summary:
          'Simulacro completo con reloj oficial, mapa de respuestas, bandera de revisión y resumen desacoplado.',
        details: [],
      },
      {
        id: 'practica-ensenar',
        title: 'Enseñar a MaIA',
        subtitle: 'Explicación activa · Tema',
        statusLabel: 'Disponible',
        statusKind: 'done',
        summary:
          'Explica un Tema con tus propias palabras para que MaIA valide tu comprensión y corrija imprecisiones.',
        details: [
          'Sesión acotada de hasta 5 turnos anclada a un Tema canónico y su Ficha de concepto.',
        ],
      },
    ],
  },
  {
    id: 'errores',
    label: 'Cuaderno de errores',
    shortLabel: 'Errores',
    heading: 'Cuaderno de errores',
    description: 'Entradas de error pendientes y Patrones de fallo detectados.',
    items: [
      {
        id: 'errores-cola',
        title: 'Repasar pendientes',
        subtitle: 'Cola diferida (≥24 h)',
        statusLabel: 'Pendiente',
        statusKind: 'pending',
        summary:
          'Aquí aparecerán las Entradas de error originadas en Práctica o Simulacro para superarlas con un Intento ágil y diferido.',
        details: [
          'Cada entrada puede etiquetarse con una de cinco razones cerradas para detectar Patrones de fallo.',
        ],
      },
    ],
  },
  {
    id: 'material',
    label: 'Material personal',
    shortLabel: 'Material',
    heading: 'Material personal',
    description: 'Documentos PDF privados aislados en tu espacio de estudio.',
    items: [
      {
        id: 'material-privado',
        title: 'Biblioteca privada en PDF',
        subtitle: 'Solo tú puedes verlos',
        statusLabel: 'Privado',
        statusKind: 'planned',
        summary:
          'Sube guías adquiridas o apuntes propios en PDF para consultar dudas puntuales con MaIA con citas por página.',
        details: [
          'Tus archivos son estrictamente privados, no se comparten con otros Aspirantes y puedes borrarlos en cualquier momento.',
        ],
      },
    ],
  },
];
