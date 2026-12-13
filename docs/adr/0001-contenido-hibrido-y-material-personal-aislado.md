# Estrategia híbrida de contenido: banco propio verificado offline y Material personal aislado

El banco global de `Reactivos` de `estudIAmx` se compone 100% de reactivos propios generados y verificados *offline* (con verificación programática en Python/SymPy para ciencias exactas, doble pase con auditor IA independiente y muestreo humano + botón de cuarentena), tomando las guías y temarios oficiales de UNAM, IPN, UAM e INBAL únicamente como especificación de estructura, dificultad y estilo de distractores. En paralelo, cada `Aspirante` puede subir sus propios PDFs adquiridos lícitamente como `Material personal` en un espacio estrictamente aislado por cuenta (RLS en PostgreSQL y Storage privado), usado solo para consulta personal con `MaIA` sin compartirse entre usuarios, sin entrenar modelos y sin mezclarse con el banco global ni los `Simulacros`.

## Considered Options

- **Ingestar guías oficiales directamente al banco compartido**: descartado por riesgos de derechos de autor en guías de paga (UNAM/IPN) y porque contaminaría los `Simulacros` con reactivos memorizados.
- **Generar reactivos y explicaciones al vuelo con LLM durante la sesión**: descartado por latencia en huecos cortos (~25 min), riesgo de alucinaciones matemáticas o históricas sin verificación previa y costo innecesario por repetición.

## Consequences

- El estudio diario (`Diagnóstico`, `Práctica`, `Simulacro` y explicaciones por inciso) opera con latencia mínima y sin depender de llamadas IA en vivo.
- El arranque del piloto requiere un pipeline *offline* en Python para producir y verificar la Ola 1 de contenido antes de abrir el flujo a Mafer.
