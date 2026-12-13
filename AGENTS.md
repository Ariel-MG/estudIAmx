## Agent skills

### Issue tracker

Issues and specs are tracked as local markdown files under `.scratch/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Uses the default five triage roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` + `docs/adr/` at the repo root). See `docs/agents/domain.md`.

### Design System

`DESIGN.md` at the repo root is the visual and UX source of truth (identity **Cuenta** + **MaIA**). Visual reference, tokens, and SVG assets live under `docs/design/` (see `docs/design/preview.html`). Follow `DESIGN.md` over framework defaults.

### Pilot deployment, migrations & checks

Read `docs/deploy/piloto-cloudflare-silver-moose.md` before deploying the web Worker, touching `silver-moose` (uses `fish` shell and SHA-256 Git objects), or running SQL migrations.

- Deploy web via `scripts/deploy-web.sh` (pins Node 24 from `~/.local/opt/node24` and `API_ORIGIN`).
- Migrations are additive-only via `scripts/migrate.sh`; verify locally with `scripts/check.sh`.
- For web-only checks (pins Node 24) run `scripts/check.sh --web-only`; create/clean isolated worktrees with `scripts/wt.sh add|rm <slug>` (auto-links `apps/web/node_modules`).
- Check `.env` key parity without printing values via `scripts/check-env.sh`.
