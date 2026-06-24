# Plinth — working journal

One `§N` per milestone/decision/fix. Root causes, not transcripts.

### §0 — Genesis
- **What:** Plinth = a library for `.3mf`/`.stl` models (store, version, search, view, print-history),
  companion to Spoolwise.
- **Name:** "Plinth" — the pedestal a model stands on; pairs tonally with Spoolwise.
- **Decision — separate app, not a Spoolwise module:** the catalog is useful with zero orders, and it
  matches the existing multi-app pattern. Cost accepted: a second deploy + auth + CORS for file fetches.
- **Decision — dual-pull integration, one linchpin id:** the only coupling is an immutable
  `model_version_id`; Spoolwise pins + snapshots it. Both directions pull (no webhooks) so each app
  survives the other being offline. Contract in `docs/integration-spoolwise.md`.
- **State:** folder scaffolded (README, CLAUDE.md, this journal, `specs/plinth-core.md`,
  `docs/integration-spoolwise.md`). No code. Owner to extend the spec before building.

### §2 — 3MF parsing decision (D1)
- **Chose `parse3mf`** (npm, MIT, React+three.js) for the viewer + geometry/colors/plates/volume/bbox; run
  headless `parse3MF(file)` client-side on upload and POST facts to Flask (no Node sidecar). **Rejected
  `watzon/three-mf`** (lower-level core-spec lib, no viewer/multicolor/plates).
- **Root cause carried forward:** neither library — nor Spoolwise's current parser — gets **per-plate print
  time + filament grams** for Bambu Studio **v2.06+**, because that data left `slice_info.config` and now
  lives only in the embedded **gcode header**. The own slicer pass must add a gcode-header fallback
  (`Metadata/plate_{n}.gcode` → `model printing time:`, `filament used [g] =`). Unrecoverable if no gcode is
  embedded → manual entry + tell user to export the sliced plate. Recorded in `specs/plinth-core.md` (D1)
  and `docs/integration-spoolwise.md` (Parsing).

### §4 — U1 catalog API landed (gate PASS, 1 iteration)
- **What:** backend CRUD + upload-as-v1 to disk. 9 routes under `/api/models/*`. 12-test pytest suite
  covering the 8 spec verify steps + edge cases (default-name-from-filename, unknown ext, empty name,
  unknown PATCH fields, cross-model version 404, multi-version increment). Storage layout:
  `STORAGE_DIR/models/{id}/v{n}_{sha[:8]}.{ext}`; SHA-256 computed-while-streaming in one pass.
- **Gate:** `pytest` clean + `coderabbit review --agent`. Iter 1 surfaced 2 *minor* findings — tmp
  `.uploading` cleanup on stream failure (real bug-class) and `datetime.utcnow` deprecation. Fixed both
  (try/except in storage, `_utcnow` helper using `datetime.now(timezone.utc)`). Iter 2: **0 findings**.
- **Root cause carried forward:** CodeRabbit CLI lives in WSL Debian, not native Windows. The /flow
  gate runs as `wsl -d Debian -e bash -lc 'cd /mnt/c/... && coderabbit review --agent -t uncommitted'`.
  Recorded so future units skip the "is it installed?" hunt.
- **State:** committed on `feat/v1-scaffold`. Tests + reviews/u1-catalog-api.md in repo. Tasks 7-13
  remain queued. Next: U2 — catalog UI (shadcn skeleton + list/detail + single-file upload).

### §3 — v1 spec firm + scaffold landed (on `feat/v1-scaffold`)
- **Spec firm (Q1–Q11):** favorites only (no collections), multi-drop upload, deferred model-to-order
  one-click, "Open in Bambu Studio" = plain download (OS file-association), SHA-256 duplicate warning,
  free-text license + author, single-user (no auth/owner_id), disk storage in a docker-compose named
  volume, auto-extracted print settings (layer/infill/supports/nozzle) from the same parse pass that
  reads time+grams, filament-stock match against Spoolwise gated by `SPOOLWISE_FILAMENTS_URL`,
  `POST /api/models/from-url` in v1 (MakerWorld scraper) with the browser extension deferred as a thin
  client over it. Full lock table in `specs/plinth-core.md` D2.
- **Scaffold:** backend (`app/__init__.py`, `app/models.py`, `app/migrations.py`, `run.py`,
  `requirements.txt`, `Dockerfile`, `docker-compose.yml`, `.env.example`) + frontend (Vite + React +
  TS + Tailwind v4 + shadcn config, dark-first theme seeded from `brand/palette.md`). Ports chosen to
  not clash with Spoolwise on the same host: Flask `5001`, MariaDB `3308`, Vite dev `5173`.
- **Root cause for the branch pivot:** I started scaffolding directly on `master` without invoking
  `/flow` and without creating a feature branch. User caught it. Recovery: doc baseline committed on
  `master` (gate-exempt — doc-only); all code/infra moved to `feat/v1-scaffold` for the CodeRabbit
  gate before merge. Standing rule reinforced: **any code/infra session opens with a feature branch
  before the first edit**, /flow invocation or not.
- **State:** scaffold is on `feat/v1-scaffold`, uncommitted, awaiting CodeRabbit gate. Next: gate →
  commit on branch → `/flow` the first feature unit (catalog: create / list / upload v1, no parse yet).

### §1 — Stack locked + brand
- **Stack:** locked to mirror Spoolwise — Flask JSON API + MariaDB (startup `ALTER TABLE` migrations) +
  React/Vite SPA (shadcn/ui + Tailwind, dark-first), disk file storage to start. So the journal/flow/
  CodeRabbit/graphify workflow and the shadcn component patterns transfer 1:1.
- **Brand:** icon = a faceted gold gem on a violet isometric plinth in a deep-indigo rounded square
  (`brand/plinth-icon.svg`; transparent mark `brand/plinth-mark.svg`). Palette **derived from the icon** —
  violet `#6E4BFF` primary, gold `#FFB23E` accent, indigo field, lavender surface — written as shadcn CSS
  variables (light/dark) in `brand/palette.md`. Decision: two-hue identity (violet + gold) only; distinct
  from Spoolwise so the apps read as a suite without clashing.
