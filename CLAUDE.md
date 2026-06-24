# Plinth — project instructions for Claude

A library for 3D model files (`.3mf` / `.stl`) with versions, search, and per-model print history.
Companion to **Spoolwise** (`../printing_app`) — see `README.md` and `docs/integration-spoolwise.md`.

## Working notes (standing instruction)
On any multi-step or multi-session task, keep a **working journal** — `JOURNAL.md` — and append a new
`§N` section **proactively** as each milestone, decision, or fix completes, **without being asked**.
Record **root causes**, not just fixes. Keep it structured (decisions + root causes + state), not a
transcript. Commit the journal alongside the related change.

## Workflow (carried over from Spoolwise — keep it consistent)
- **Development via `/flow`:** spec → build → objective gate (build/test/lint + CodeRabbit + live
  verification) → fix the named failures → land. Specs live in `specs/<name>.md`, gate records in
  `reviews/<name>.md`. Output stays terse (ponytail): decisions, blockers, results — no narration.
- **Commit-safe gate:** before any commit/push of code or infra, run CodeRabbit on the changed files and
  fix Critical issues first. Trivial/doc-only changes (README, journal, comments, pure markdown) may skip
  it. Never `git commit`/`git push` directly for code/infra without the gate.
- **UI:** build new components via 21st.dev Magic, then validate with the `ui-ux-pro-max` skill against
  one design system. Reuse Spoolwise's design language (shadcn/ui + Tailwind) so the two apps feel like a
  suite.

## Integration contract (do not drift from this without updating both sides)
- The link to Spoolwise is a single immutable **`model_version_id`**. Plinth issues it; Spoolwise pins it
  on a plate/order and **snapshots** the model name + thumbnail so its orders render even if Plinth is down.
- Both integration directions are **pull**; no webhooks/event bus.
- Auth between the apps is a **service token** (not public CORS) — usage/cost data is private.
- Plinth is a **soft dependency** of Spoolwise: never make a Spoolwise print-time path hard-require Plinth.
- Keep Spoolwise's local `.3mf` upload+parse working as a fallback for one-off prints not in the catalog.

## Dev stack (locked — mirror Spoolwise)
Same shape as Spoolwise so the workflow + skills transfer 1:1.

- **Backend:** Flask JSON API + MariaDB via `docker compose`. Additive `ALTER TABLE` migrations applied at
  app startup (`app/migrations.py:run_additive_migrations`), no Flask-Migrate — exactly like Spoolwise's
  `_run_additive_migrations`.
- **Frontend:** React + Vite SPA, **shadcn/ui + Tailwind v4**, dark-mode first (`<html class="dark">`).
  Vite (`frontend/vite.config.ts`) proxies `/api`, `/files`, `/static` to Flask using the `127.0.0.1`
  IPv4 literal (not `localhost`).
- **File storage:** disk under `/data/storage` inside the container, mounted as the named volume
  `storage` in `docker-compose.yml` so files survive container rebuilds. Local dev outside Docker uses
  `STORAGE_DIR=./storage` (gitignored).
- **Ports (non-clashing with Spoolwise on the same host):**
  | Service | Host | Container |
  |---|---|---|
  | Plinth Flask | `5001` | `5001` |
  | Plinth MariaDB | `3308` | `3306` |
  | Plinth Vite (dev only) | `5173` | — |
  | (Spoolwise Flask) | `5000` | — |
  | (Spoolwise MariaDB) | `3307` | — |
- **Run it:**
  ```
  cp .env.example .env             # then edit PLINTH_SERVICE_TOKEN etc.
  docker compose up --build        # backend + DB
  cd frontend && npm install && npm run dev   # SPA at http://127.0.0.1:5173
  ```
- **Seed:** `scripts/seed_dev.py` (added with the first feature that needs sample data — empty for now).
- **Env vars** (see `.env.example`): `DATABASE_URL`, `STORAGE_DIR`, `MAX_UPLOAD_MB`,
  `SPOOLWISE_FILAMENTS_URL`, `SPOOLWISE_USAGE_URL`, `SPOOLWISE_SERVICE_TOKEN`, `PLINTH_SERVICE_TOKEN`.
  Spoolwise URLs left empty → filament-match + history panels hide gracefully (soft dependency).

## Design system (locked)
Brand and palette live in `brand/` — **violet primary + gold accent on a deep-indigo field**, all pulled
from `brand/plinth-icon.svg`. Use `brand/palette.md` (shadcn CSS variables, light/dark) as the theme seed.
Navbar/favicon use `brand/plinth-mark.svg`. Reuse Spoolwise's component patterns (shadcn) so the two apps
read as one suite, but with Plinth's own violet/gold identity.

## Sibling repos
- `../printing_app` — Spoolwise (Flask + React SPA + MariaDB). Its `/api/models/usage` (to be added) feeds
  Plinth's print history; its OrderForm will consume Plinth's `/versions/{vid}/plates`.
