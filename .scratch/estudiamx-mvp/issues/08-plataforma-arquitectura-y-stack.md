# Plataforma cliente, arquitectura y stack técnico

Type: grilling
Status: resolved
Blocked by: 02, 04, 05, 06

## Question

Con el modelo de dominio, los flujos principales y la estrategia de IA ya aterrizados, ¿cuál es la plataforma cliente y el stack técnico óptimo para un solo desarrollador que busca lanzar rápido el piloto de Mafer pero con una base limpia para escalar?

Decisiones clave a resolver:
1. **Plataforma cliente**: Aplicación web responsive / PWA (mobile-first) vs. Flutter vs. Kotlin Multiplatform (evaluando velocidad de iteración con 1 dev, experiencia en huecos de 25 min en celular + simulacros largos en computadora, fricción de distribución/tiendas y mantenimiento).
2. **Arquitectura de datos y backend**: Modelo de persistencia, sincronización y despliegue sencillo/económico para 1 desarrollador.
3. **Capa de IA**: Proveedor/modelos de LLM, control de costos y separación entre generación offline/batch de materiales vs. llamadas en tiempo real.

## Answer

Se cierra la plataforma cliente, arquitectura de backend/datos, infraestructura de despliegue para el piloto y arquitectura de la capa de IA para 1 desarrollador:

### 1. Plataforma cliente y Frontend
- **Plataforma**: **Aplicación Web responsiva instalable (PWA)** en lugar de Flutter o Kotlin Multiplatform. Maximiza velocidad de iteración (despliegues instantáneos sin tiendas), aprovecha directamente el Design System **Cuenta** (`docs/design/design-tokens.css`, SVG maestros y accesibilidad HTML nativa) y cubre desktop, **Galaxy Tab S9+** (12.4" horizontal) y huecos cortos de ~25 min en celular con una sola base de código.
- **Stack Frontend**: **React + TypeScript + Vite** (`vite-plugin-pwa`), renderizado nativo de fórmulas matemáticas con **KaTeX** y gráficos en **SVG determinístico**.
- **Modo sin conexión y recordatorios (MVP)**:
  - **Tolerancia a micro-cortes** (no *offline-first* completo): la PWA guarda localmente en el navegador el estado de la `Práctica` o `Simulacro` en curso y sincroniza los `Intentos` al recuperar señal; requiere conexión para iniciar sesiones nuevas y consultar a `MaIA`.
  - **Sin notificaciones push** en el MVP (se preserva la sobriedad del producto; se reevalúa post-piloto según retroalimentación de Mafer).

### 2. Backend, datos y acceso del piloto
- **Stack Backend**: **Python (FastAPI)** empaquetado en contenedor **Docker**. Unifica en un solo lenguaje la API, el motor determinístico (`Plan de estudio`, `Dominio de tema`, `Calendario semanal`, `Cuaderno de errores` y `Patrones de fallo`), la verificación matemática simbólica (`SymPy`), el manejo de PDFs de `Material personal` y los SDKs de IA.
- **Persistencia, Auth y Storage**: **Supabase** (PostgreSQL gestionado + Auth + Storage privado).
  - Las entidades de catálogo (`Institución`, `Área / División`, `Carrera`, `Examen de admisión`, `Sección teórica`, `Componente práctico` y reglas de ponderación) se modelan como datos configurables en Postgres para facilitar extensibilidad post-MVP sin rehacer el esquema.
  - Aislamiento estricto por `Aspirante` mediante **Row Level Security (RLS)** en PostgreSQL y buckets privados de Storage para `Material personal` (con borrado total disponible).
- **Acceso en el piloto**: **Auth real** (correo / Google en Supabase) restringida a **lista blanca de correos** (solo invitadas: Mafer y cuentas de prueba del desarrollador). Evita flujos de registro público en el piloto dejando probado el aislamiento multi-`Aspirante`.

### 3. Infraestructura de despliegue (\$0/mes en piloto) y ruta de escalado
Investigación de respaldo en [aws-hosting-y-llm-local.md](../research/aws-hosting-y-llm-local.md).
- **Frontend (PWA)**: **Cloudflare Pages** (\$0/mes, despliegues por Git y HTTPS automático).
- **Backend FastAPI + Microservicio LLM local**: ambos corriendo en el servidor local **`silver-moose`** (OptiPlex 7070, CachyOS Linux, **NVIDIA RTX A4000 16 GB VRAM**, 31 GB RAM), expuesto de forma segura mediante **Cloudflare Tunnel + Cloudflare Access** (\$0/mes), con validación de JWT de Supabase en FastAPI.
- **Trade-off asumido y ruta de escalado**: en el piloto se prioriza costo \$0/mes y latencia mínima entre FastAPI y la RTX A4000, asumiendo la dependencia de red/energía de `silver-moose`. Al crecer más allá del piloto, como FastAPI ya corre en Docker y todo el estado vive en Supabase, basta mover el contenedor de FastAPI a nube ligera (Fly.io / Railway o AWS Lightsail con Tailscale nativo) dejando `silver-moose` solo como microservicio LLM detrás de Cloudflare Tunnel + Access *Service Token* o Tailscale.

### 4. Capa de IA y alcance actualizado de `MaIA`
- **Adaptador multimodelo en FastAPI**: interfaz compatible con OpenAI / LiteLLM configurable por entorno para alternar sin tocar código entre modelos locales en `silver-moose` (Ollama/vLLM: p. ej. Gemma 4 12B, Qwen 3.6) y APIs en la nube (Google Gemini, Anthropic, etc.), evaluando calidad sobre el *golden set*.
- **Generación *offline***: scripts Python corriendo en `silver-moose` (modelos locales + APIs de distinta familia para el doble pase auditor + `SymPy`) que producen y verifican `Reactivos`, variaciones y `Fichas de concepto` antes de publicarlos a Supabase.
- **`MaIA` en vivo**:
  - Proveedor principal en piloto: microservicio LLM local en **`silver-moose` (RTX A4000)** con respuestas en **streaming SSE** (respetando el límite de 100 s de Cloudflare Tunnel y usando jobs asíncronos para ingesta de PDFs).
  - **Respaldo automático (*fallback*)**: **Google Gemini API** (con tope de gasto mensual en servidor) cuando un PDF de `Material personal` excede la VRAM/contexto local o el servicio LLM local falla.
- **Alcance de `MaIA` (mini-hilo contextual acotado)**: se mantiene la prohibición de un chat libre global o burbuja flotante, pero se amplían los contextos permitidos de `MaIA` a **mini-hilos contextuales acotados (3–5 turnos)** anclados a la vista actual, incluyendo dudas sobre el `Tema` / `Ficha de concepto` en curso y ayuda breve sobre cómo usar la pantalla actual.

### Actualizaciones de dominio y diseño
- Actualizado [GLOSSARY.md](../../../GLOSSARY.md): ampliada la definición de `MaIA` para incluir dudas contextuales de `Tema`/`Ficha de concepto` y ayuda breve de uso de la pantalla actual mediante mini-hilos acotados.
- Actualizado [DESIGN.md](../../../DESIGN.md): alineada la sección `6.1` y el checklist de aceptación con los contextos ampliados de `MaIA` (manteniendo la prohibición de chat libre global y burbuja flotante).
