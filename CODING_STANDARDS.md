# Coding Standards (Review Guide)

Judgement-call rules enforced by `/code-review`. Mechanical checks (`ruff`, `tsc`, `vitest`, `a11y-design.test.ts`, RLS, `search_path`, additive migrations) run via `scripts/check.sh` and CI.

## 1. Server-side invariants (never UI-only)

- Enforce critical study and evaluation rules in FastAPI, not only in the React client:
  - `Simulacro` timer expiry, idempotent finalization, and official per-`Materia` quotas.
  - `MaIA` lock during an active `Simulacro` and persisted mini-thread turn limits (3–5 turns).
  - `Material personal` deletion and quota checks routed through the backend so Storage and PostgreSQL stay consistent.
- Engine-computed tables (plan, mastery, patterns, error notebook state) remain read-only for `authenticated` in Supabase; writes go through backend logic.

## 2. Deterministic engine vs. MaIA boundary (ADR 0002)

- Keep planning, `Dominio de tema`, `Calendario semanal`, anti-debt, time-stall detection, `Cuaderno de errores`, and `Patrones de fallo` 100% deterministic.
- `MaIA` only appears in the 5 allowed contextual mini-threads; never add a global chat, floating bubble, or automatic `Objetivo de admisión` mutation.
- Every `MaIA` surface must degrade cleanly to "no disponible" without blocking study flows.

## 3. Pilot safety & data model

- Migrations are strictly additive while Mafer uses the pilot: never drop/truncate tables or columns or reset existing `Aspirante` progress.
- Keep academic catalog entities (`Institución`, `Área / División`, `Carrera`, `Examen de admisión`, weights, option counts) data-driven in PostgreSQL rather than hardcoded in Python or TypeScript.
- Never log, echo, or commit secrets (`.env`, tokens, keys).

## 4. Domain language & Cuenta design discipline

- Use canonical terms from `GLOSSARY.md` in UI copy, API payloads, and docs (e.g., `Simulacro` rather than «examen»); banned `MaIA` aliases (`Tutor IA`, `chatbot`, `bot`, `asistente`) are enforced mechanically in `apps/web/src/a11y-design.test.ts`.
- Follow `DESIGN.md`: no side accent borders (`border-left`) or heavy shadows on cards, no gamification (streaks, XP, confetti, rankings), no red alert colors (use `ochre`), and keep `Dibujo protegido` protected from replanning.
- Route global keyboard shortcuts inside `Modo Foco` through `useFocusSession` / `useFocusSecondaryLayer`, and avoid attaching ad-hoc `window` `keydown` listeners outside Focus.
