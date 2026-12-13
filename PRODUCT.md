# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Primary user (pilot):** Mexican high-school **Aspirantes** preparing for undergraduate admission exams to public institutions in Mexico (UNAM, IPN, UAM, and INBAL).
- **Current pilot scope:** Private allowlisted pilot for a single Aspirante (Mafer), targeting admission exams expected in June–July 2027 (official call dates not yet published):
  - **Objetivos de admisión Principales (~75 % weight):** UNAM Área 4 (Diseño Industrial), UAM División CAD (Diseño Industrial), and INBAL (Artes Visuales).
  - **Objetivo de admisión Secundario (~25 % weight):** IPN Área 1 (Ing. Bioquímica).
- **Open decision:** Broader multi-Aspirante public launch, public signup, and marketing/landing surfaces remain open for a later stage after pilot validation.

## Product Purpose

**estudIAmx** is a personalized digital workshop notebook (*cuaderno de taller digital*) that structures long-term exam preparation across multiple admission targets into a single unified **Plan de estudio**, translates it into a realistic **Calendario semanal** of **Bloques de estudio**, supports focused **Práctica** and faithful **Simulacros**, and turns mistakes into actionable **Entradas de error** and **Patrones de fallo**.

**Pilot success criteria:** Mafer can consistently complete weekly **Bloques de estudio**, review **Patrones de fallo** in her **Cuaderno de errores**, and finish realistic timed **Simulacros** without friction across desktop and tablet.

## Positioning

Unlike generic test-prep platforms, gamified study apps, or open-ended AI tutor chatbots, **estudIAmx** separates deterministic academic planning from bounded contextual AI:

- **100 % deterministic planning and evaluation engine:** **Dominio de tema**, **Fases**, **Calendario semanal** generation/micro-adjustments, anti-debt policy, *atasco de tiempo* detection, **Cuaderno de errores**, and **Patrones de fallo** run as auditable, predictable backend logic—never improvised by an LLM.
- **Offline-verified original question bank:** Global **Reactivos** are 100 % original items verified offline (including programmatic math/science checks and independent auditing), calibrated to official UNAM, IPN, UAM, and INBAL syllabi without ingesting copyrighted commercial guides or generating unverified items on the fly.
- **Strictly isolated personal material:** Each Aspirante's uploaded PDFs (**Material personal**) stay private to their account for contextual consultation with **MaIA**, never shared, never used for training, and never mixed into the global bank or **Simulacros**.
- **Bounded contextual AI (MaIA):** **MaIA** operates only in short contextual mini-threads (3–5 turns) anchored to specific moments—never as a global freeform chat, floating bubble, or mascot—and core study continues uninterrupted if the LLM service is unavailable.

## Operating Context

- **Study rhythm (pilot):** Short ~25-minute gaps, a 60-minute evening block, and three weekly 40-minute sessions of protected paper drawing (**Componente práctico** / *Dibujo protegido*) that are never auto-displaced when replanning and are logged manually without AI grading.
- **Devices & environments:** Responsive installable PWA prioritized for desktop and landscape/portrait tablet (Galaxy Tab S9+ validation pending), with mobile support. Must tolerate brief connectivity drops by preserving in-progress **Práctica** or **Simulacro** state and syncing **Intentos** upon reconnection.
- **Core workflows:**
  1. **Entrevista inicial** → **Diagnóstico** → unified **Plan de estudio** (*Cimientos*, *Refuerzo dirigido*, *Simulacros por Institución*, *Afinación final*) with **Puntos de control**.
  2. Weekly execution of **Bloques de estudio** (*Planeado*, *Completado*, *Omitido* without penalty) and **Sesiones de estudio** (including distraction-free **Foco** mode with timestamp-based clock and explicit pause).
  3. **Práctica** (with explicit evaluation and verified explanations per option) and **Simulacro** (timed, institution-faithful, hiding solutions and answer-revealing AI queries until the **Intento** finishes).
  4. **Cuaderno de errores** (**Entradas de error** tagged by failure reason, cleared only via deferred accurate and agile **Intentos**) and **Patrones de fallo** review.
  5. Private **Material personal** PDF consultation with verifiable page citations (or explicit statement when evidence is absent).

## Capabilities and Constraints

- **Canonical domain terminology (`es-MX`):** Strictly preserve the vocabulary in `GLOSSARY.md` (e.g., *Aspirante*, *Institución*, *Área/División*, *Carrera*, *Objetivo de admisión*, *Sección teórica*, *Componente práctico*, *Materia*, *Tema*, *Entrevista inicial*, *Diagnóstico*, *Dominio de tema*, *Plan de estudio*, *Fase*, *Punto de control*, *Calendario semanal*, *Bloque de estudio*, *Sesión de estudio*, *Reactivo*, *Ficha de concepto*, *Material personal*, *Práctica*, *Simulacro*, *Intento*, *Cuaderno de errores*, *Entrada de error*, *Patrón de fallo*, *MaIA*). Never substitute *usuario/alumno*, *onboarding*, *roadmap*, *quiz/mock*, *XP/nivel*, or *chatbot/tutor IA/bot/asistente*.
- **MaIA allowed contexts (only these five):**
  1. Interpreting the open closing of **Entrevista inicial** with a verifiable summary before building the **Plan de estudio**.
  2. Synthesizing **Patrones de fallo** and **Puntos de control** strictly from recorded evidence.
  3. Answering targeted questions on a **Reactivo** step or **Tema** / **Ficha de concepto** (disabled for answer revelation during an active **Simulacro**).
  4. Answering private queries over an Aspirante's **Material personal** with page references.
  5. Brief on-demand guidance on how to use the current screen.
- **Explicitly out of scope:** Admission paperwork/convocatorias tracking, institutions outside UNAM/IPN/UAM/INBAL, AI grading of drawings, payments/subscriptions, community/social features, rankings, gamification (streaks, XP, badges, confetti), parent/tutor dashboards, and global freeform AI chat.
- **Open decisions / unconfirmed pilot inputs:** Exact weekly hours/days, weight split among the three primary admission targets, official 2027 exam dates, and mobile top-vs-bottom navigation preference remain to be validated with Mafer.

## Brand Commitments

- **Official names:** Always **estudIAmx** and **MaIA** (including accessible names; never isolate "IA" as a standalone mark).
- **Approved identity:** **02 / Cuenta** (binding visual specification and master SVG assets live in `DESIGN.md` and `docs/design/`). The estudIAmx mark represents an open notebook; the MaIA mark represents the Mayan numeral eight (three dots over a bar: mathematical reference, not folkloric ornament).
- **Voice & tone (`es-MX`):** Natural Mexican Spanish, informal *tuteo*, direct, calm, and respectful. Explanations stay concise (2–4 lines describing the step, evidence, or next action). Zero patronizing cheerleading ("¡Excelente!", "¡Tú puedes!"), decorative emojis, guilt/punishment ("fallaste" → "Revisa este procedimiento"), or admission promises.

## Evidence on Hand

- **Canonical product & architecture docs:** `GLOSSARY.md`, `DESIGN.md`, and ADRs in `docs/adr/0001-contenido-hibrido-y-material-personal-aislado.md`, `docs/adr/0002-motor-deterministico-y-maia-contextual.md`, and `docs/adr/0003-arquitectura-piloto-pwa-fastapi-silver-moose-supabase.md`.
- **Master brand & design kit assets:** `docs/design/logos/`, `docs/design/icons/`, `docs/design/design-tokens.json`, `docs/design/design-tokens.css`, and reference prototype `docs/design/preview.html`.
- **Working pilot codebase:** PWA frontend in `apps/web/`, FastAPI backend in `apps/api/`, and offline content pipeline in `packages/content-pipeline/`.
- **Absences that future work must not fabricate:**
  - Wave 1 verified **Reactivos** bank is still in progress; all sample items, states, failure patterns, and attempts in previews/fixtures are fictional and do not represent real performance or official exam formats.
  - Real-device validation with Mafer (including Galaxy Tab S9+ keyboard/touch testing) has not been completed yet.
  - No real testimonials, student outcomes, pass-rate benchmarks, or official 2027 admission dates exist.

## Product Principles

1. **Serenity over stimulation:** The study item, reasoning, and review always take the foreground; the interface never competes for attention or gamifies learning.
2. **Deterministic precision:** Planning, mastery tracking, error capture, and exam simulation follow transparent, verifiable rules with explicit states and action-oriented verbs.
3. **Autonomy without guilt:** Aspirantes can inspect their plan, resume study, and see what needs attention; omitted blocks are neutral facts, never penalized.
4. **Continuity of context:** Preserve selections, answers, elapsed time, and scroll/list position across views, focus mode transitions, and brief offline interruptions; protect manual practice time (*Dibujo protegido*).
5. **Bounded, evidence-grounded AI:** MaIA intervenes only where contextual explanation or synthesis adds value, cites private PDF evidence honestly, and never invents data or reveals answers prematurely.

## Accessibility & Inclusion

- **Target standard:** WCAG AA compliance verified in implementation (not merely token-level math), supporting both light and dark themes.
- **Reflow & zoom:** Must reflow cleanly down to 320 CSS px and up to 200 % zoom without truncating **Reactivo** prompts, mathematical notation, long PDFs, or primary actions.
- **Input & assistive technology:** Full keyboard navigation, logical focus order, visible focus indicators, no focus traps, focus restoration on dialogs and master-detail back navigation, accessible names describing actions, and touch-friendly targets (minimum 44 × 44 px) across desktop, tablet (touch + hardware keyboard), and mobile.
- **Sensory & motion:** Never rely on color alone to convey semantic state; respect `prefers-reduced-motion`; never use aggressive alerts, red error alarms, or anxiety-inducing countdown animations.
