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
  heading: string;
  description: string;
  items: MasterItem[];
}

export const DESTINATIONS: DestinationConfig[] = [
  {
    id: 'plan',
    label: 'Plan de estudio',
    heading: 'Plan de estudio',
    description: 'Calendario semanal y bloques de estudio organizados por prioridad y fase.',
    items: [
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
        id: 'plan-resumen',
        title: 'Resumen del piloto',
        subtitle: 'Fases · 4 instituciones',
        statusLabel: 'Planeado',
        statusKind: 'planned',
        summary:
          'Tu ruta de preparación unifica UNAM, IPN, UAM e INBAL en cuatro fases: Cimientos, Refuerzo dirigido, Simulacros por Institución y Afinación final.',
        details: [
          'Las ranuras cortas (~25 min) priorizan Práctica de un Tema o repaso del Cuaderno de errores.',
          'Los Componentes prácticos (como dibujo en papel) permanecen protegidos frente a replanificaciones.',
          'Un Bloque de estudio no realizado pasa a Omitido sin acumular deuda.',
        ],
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
    ],
  },
  {
    id: 'errores',
    label: 'Cuaderno de errores',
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
    heading: 'Material personal',
    description: 'Documentos PDF privados aislados en tu espacio de estudio.',
    items: [
      {
        id: 'material-privado',
        title: 'Biblioteca privada en PDF',
        subtitle: 'Aislamiento por Aspirante',
        statusLabel: 'Planeado',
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
