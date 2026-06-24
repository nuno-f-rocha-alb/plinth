# plinth-core (v1 spec — FIRM)

> First-unit spec, locked after the Q1–Q11 interview. `/flow` runs against this until v1 ships.

## Objective
A single-user library for `.3mf`/`.stl` models — store, version, search, 3D-preview, parse plates, and
project Spoolwise print history per model. Companion to Spoolwise (`../printing_app`); contract in
`../docs/integration-spoolwise.md`.

## v1 — what ships

### Catalog
- [ ] **Models CRUD:** create / list / search / edit / delete.
- [ ] **Metadata:** `name`, `source_url`, `tags[]`, `category`, **`license`** (free-text), **`author`**
      (free-text), `notes`, `thumbnail`.
- [ ] **Favorites:** `favorite` boolean on the model (single star toggle, list-filter). *(Q1 = B)*
- [ ] **Search / sort / filter:** by `q`, `tag`, `material`, `source`, `favorite`.

### Files & versions
- [ ] **Upload `.3mf` / `.stl`.** Re-upload to an existing model → new immutable version, old kept. Each
      version has an immutable `model_version_id`. Raw download per version.
- [ ] **Multi-file drag-drop** in v1: drop N files → N new models (name from filename). *(Q2 = A)*
- [ ] **Duplicate hash:** `sha256` column per version. Upload that matches an existing hash → warning
      ("already version N of model X — upload anyway?"). *(Q5 = A)*

### Parse-on-upload (two passes — Decision D1)
1. **Geometry / colors / plates / volume** via `parse3mf` (npm, MIT — runs **client-side** via headless
   `parse3MF(file)`, POSTs the derived facts to Flask; backend stays Python-only).
2. **Print time + per-filament grams + print settings** via an own slicer-metadata pass:
   - Read `slice_info.config` (`prediction`, `used_g`) — classic Bambu.
   - Fall back to the embedded gcode header (`Metadata/plate_{n}.gcode` → `model printing time:` +
     `filament used [g] =`) for Bambu Studio v2.06+.
   - **Also extract** `layer_height`, `infill_sparse_density`, `support_used`, `nozzle_diameter`
     (read-only display on the version page). *(Q9 = A — free while parsing is open)*
   - If no gcode + no slice predictions → fall back to manual entry + tell user to **export the sliced
     plate**.
- Merged result is exposed at `GET /api/models/{id}/versions/{vid}/plates` for Spoolwise prefill. Shape
  matches Spoolwise's existing OrderForm consumer:
  `{ index, name, print_time_hours, filaments:[{type,color,used_g,matched}], thumb }`.

### Filament-stock match (flagged)
- [ ] On the model page, call Spoolwise `GET /api/filaments` (service token, Direction 3) → match each
      parsed filament by `type` + `color_hex` (closest match) → show "✓ in stock" / "✗ need PLA red".
      *(Q10 = B)*
- [ ] **Flag:** `SPOOLWISE_FILAMENTS_URL` env. Without it (or on fetch error) → silently fall back to
      display-only (parsed filament list, no stock indicator). Ships dark until Spoolwise's service-token
      endpoint lands.

### Viewer
- [ ] **`.3mf`** → `parse3mf`'s `<Viewer>` (three.js, multicolor).
- [ ] **`.stl`** → reuse Spoolwise's `STLViewer` approach (port the component).

### Print history (projection from Spoolwise)
- [ ] Model page calls Spoolwise `GET /api/models/usage?version_ids=…` (service token) → per version:
      `{ print_count, total_filament_g, total_cost, total_hours, last_printed_at }`. Plinth stores
      nothing. Same flag fallback as above: no flag → history panel hidden.

### Quick actions per version
- [ ] **Download** raw file.
- [ ] **Open in Bambu Studio:** plain download link (`<a href="…/file">`) — OS file-association opens
      Bambu Studio if it's the default `.3mf` handler. *(Q4 = A)*

### Import from URL
- [ ] `POST /api/models/from-url` — accepts a MakerWorld URL (v1; Printables / Thingiverse added on
      demand). Plinth downloads the file, scrapes `name` / `author` / `license` / `thumb` / `source_url`,
      runs both parse passes, creates the model. *(extra Q = A)*
- [ ] A paste-URL field on the Plinth UI shells this endpoint. Future browser extension is a thin client
      over the same endpoint (out of v1).

## Integration (v1)
- [ ] Plinth issues stable `model_version_id`; exposes `/versions/{vid}/plates` + `/file`.
- [ ] **Service-token auth** between apps (`PLINTH_SERVICE_TOKEN` on Plinth side; matches the token
      Spoolwise sends).
- [ ] **Soft dependency:** Spoolwise being down → no impact. Plinth being down → filament-match + history
      panels hide; rest of Plinth works.

## Stack & design (locked)
- **Backend:** Flask JSON API + MariaDB via `docker compose`. Additive `ALTER TABLE` migrations at app
  startup (mirror Spoolwise's `_run_additive_migrations`).
- **Frontend:** React + Vite SPA, **shadcn/ui + Tailwind**, dark-first. Vite proxies `/api`, `/files`,
  `/static` to Flask. Use `127.0.0.1` (not `localhost`).
- **Storage:** disk under `storage/` (gitignored). In `docker-compose.yml` it's a **named volume** so
  files survive rebuilds. *(Q8 = A)*
- **Single-user:** no auth, no `owner_id` columns. Service token only protects the Spoolwise integration
  surface. *(Q7 = A)*
- **Theme:** violet primary + gold accent on deep indigo — `brand/palette.md` is the CSS-variable seed.

## Out of scope (v1 — confirmed deferred)
- Collections / folders. *(Q1)*
- Model-to-order one-click button from Plinth. *(Q3 — Direction 1 already covers the workflow)*
- Browser extension. *(extra Q — endpoint built in v1, extension is the future client)*
- Multi-user / auth. *(Q7)*
- S3-style storage. *(Q8)*
- Editing/slicing in-app. Public sharing. Auto-sync / webhooks.

## Definition of done (objective gate)
- Backend: `docker compose up` boots; Flask serves `/api/health`.
- DB: additive-migration startup runs idempotently on a fresh and a non-fresh schema.
- Frontend: `npm run build` + `npm run lint` clean; SPA hits Flask via the Vite proxy in dev.
- CodeRabbit clean on the diff (no Critical).
- **Live verify** — D1 fixture available at repo root: `NUGOTH_11THED_2x4x4_A1.3mf` (20 MB Bambu A1 file,
  gitignored). Use this for the parse-pass gate; if it lacks embedded gcode, fall back per D1 hard-limit.
  1. Upload a `.3mf` → it parses (plates, colors, time, grams, print settings), lists, previews.
  2. Re-upload → v2 created with v1 retained; both downloadable.
  3. Drop 3 files at once → 3 models created.
  4. Re-upload a byte-identical file → duplicate warning.
  5. `GET /versions/{vid}/plates` returns the Spoolwise-shaped payload.
  6. With `SPOOLWISE_FILAMENTS_URL` set to a stub → in-stock indicators render. Without it → no panel,
     no error.
  7. `POST /api/models/from-url` with a MakerWorld URL → model created with scraped metadata.

## Decisions

### D1 — 3MF parsing/viewer: `parse3mf` + own time/grams pass
*(unchanged from prior draft; copied here so the spec is self-contained)*
- **Use `parse3mf`** for the 3D **viewer** and geometry/colors/plates/volume/bbox. Headless
  `parse3MF(file)` runs client-side on upload, POSTs facts to Flask.
- **Rejected `watzon/three-mf`** — lower-level, no viewer/multicolor/plates.
- **`parse3mf` does NOT provide print time or per-filament grams.** Those + print settings stay an own
  pass: `slice_info.config` (classic) **+ gcode-header fallback** (Bambu v2.06+).
- **Hard limit:** no gcode + no slice predictions → unrecoverable → manual entry, tell user to export the
  sliced plate.
- **Gate note:** verifying D1 needs a real Bambu v2.06+ `.3mf` *with gcode embedded*.

### D2 — v1 scope locked from interview (Q1–Q11)
| Q | Topic | Lock |
|---|---|---|
| 1 | Collections vs favorites | **Favorites only** (boolean flag) |
| 2 | Bulk import | **Multi-file drag-drop** (no folder/dedupe walker) |
| 3 | Model-to-order one-click | **Deferred** — Direction 1 covers it |
| 4 | "Open in Bambu Studio" | **Plain download link** (OS file-association) |
| 5 | Duplicate detection | **SHA-256 hash + upload-time warn** |
| 6 | License / attribution | **Free-text** `license` + `author` strings |
| 7 | Multi-user | **Single-user**, no auth, no `owner_id` |
| 8 | Storage | **Disk**, docker-compose named volume |
| 9 | Print settings | **Auto-extract** (layer / infill / supports / nozzle), read-only |
| 10 | Filament-stock match | **Spoolwise `/api/filaments` match**, gated by env flag |
| extra | MakerWorld extension | **Endpoint in v1** (`from-url`), extension deferred |

## Open / next-up (post-v1, not part of this gate)
- Collections / folders if the catalog crosses ~50 models and tags stop being enough.
- Browser extension (MakerWorld → Plinth one-click) — thin client over `/api/models/from-url`.
- Model-to-order one-click from Plinth (depends on Spoolwise Direction 3 endpoint).
- Manual "Print notes" free-text field per model (cheap addition if A in Q9 isn't enough).
- Printables / Thingiverse scrapers for `from-url`.
- Multi-user scoping if Plinth ever moves off the LAN.
