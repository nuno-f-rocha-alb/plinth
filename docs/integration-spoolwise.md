# Plinth ⇄ Spoolwise — integration contract

The entire coupling is **one immutable id: `model_version_id`**, issued by Plinth and pinned by Spoolwise.
Both directions are **pull**. Each app keeps working if the other is offline.

```
Plinth (files · versions · parsed plates · tags · source links · print-history projection)
   ▲  │
   │  └─ (1) Spoolwise OrderForm pulls a version's parsed plates → prefill an order
   │
   └──── (2) Plinth pulls usage for its models                  ← Spoolwise /api/models/usage
```

## Ownership (source of truth)
| Concern | Owner |
|---|---|
| Model files, versions, catalog metadata, tags, source URLs, parsed plate metadata, thumbnails | **Plinth** |
| Orders, plates, costs, filament/stock, print/deliver state | **Spoolwise** |
| Print history per model | **Spoolwise data, projected by Plinth** (Plinth stores none of it) |

## Direction 1 — Spoolwise imports a model from Plinth
- Spoolwise "Import from library" → `GET /api/models/{id}` (browse) then
  `GET /api/models/{id}/versions/{vid}/plates` → prefill plates (print time, filaments, weights, thumbs).
- On save, Spoolwise stores `model_version_id` on the order/plate **and snapshots** `model_name` +
  `thumbnail_url` so the order renders without Plinth.
- The STL viewer fetches `GET /api/models/{id}/versions/{vid}/file` (needs CORS for the viewer origin, or
  a short-lived signed URL).
- **Fallback preserved:** Spoolwise's existing local `.3mf` upload+parse stays for one-off prints.

## Direction 2 — Plinth shows print history
- Plinth calls **Spoolwise** `GET /api/models/usage?version_ids=…` (service token) → per version:
  `{ print_count, total_filament_g, total_cost, total_hours, last_printed_at }`.
- One batched call renders every model card's history. Plinth caches if needed.

## Endpoints — Plinth (this app exposes)
- `GET    /api/models` — list/search (`q`, `tag`, `material`, `source`).
- `POST   /api/models` — create (multipart; first file → version 1).
- `GET    /api/models/{id}` — detail + versions + print-history summary.
- `PATCH  /api/models/{id}` — edit metadata/tags.
- `DELETE /api/models/{id}` — remove model (and versions).
- `POST   /api/models/{id}/versions` — upload a new version.
- `GET    /api/models/{id}/versions/{vid}` — version metadata.
- `GET    /api/models/{id}/versions/{vid}/file` — raw `.3mf`/`.stl` download.
- `GET    /api/models/{id}/versions/{vid}/plates` — **linchpin**: parsed plates Spoolwise prefills from.
  Shape must match what Spoolwise's OrderForm already consumes from its local parser (per plate:
  `index, name, print_time_hours, filaments:[{type,color,used_g,matched}], thumb`). See parsing note below.
- `GET    /api/models/{id}/thumbnail`.

## Parsing (decided — mirrors Plinth spec D1)
The `/plates` payload is built from **two passes**, because no single library gives all of it:
- **`parse3mf`** (npm, MIT) → geometry, colors, `plates[]`, volume, bbox. Drives the viewer too.
- **Own slicer-metadata pass** → `print_time_hours` + per-filament `used_g`, which `parse3mf` does NOT
  expose. Source: `slice_info.config` `prediction`/`used_g` (classic Bambu) **or the embedded gcode header**
  (`Metadata/plate_{n}.gcode`) for Bambu v2.06+. This is the **same gap Spoolwise has today** in
  `_parse_bambu_3mf`; fix it once and keep the two parsers' output shape identical so either app can serve
  `/plates`. If a `.3mf` embeds no gcode and no predictions, time/grams are unrecoverable → manual entry.

## Direction 3 — programmatic filament list + order create (API client → Spoolwise)
Enables "model-to-order": an API client (Plinth, or automation) reads what filament is available and
creates a Spoolwise order without the web UI. The endpoints already exist but are **session-gated** — the
work is exposing them over the **service token**, not new logic.
- `GET /api/filaments` (service token) → per filament: `id, name (brand), material, color, color_hex,
  physical_stock_g (on-hand = "available"), stock_g (reserved/after orders), avg_price_per_kg`. "Available
  quantity" for "can I print this now?" = **physical/on-hand**, not reserved.
- `POST /api/orders` (service token) → same payload the OrderForm sends (incl. optional
  `model_version_id` + `price_per_kg_override` per filament line). Returns the created order + stock warnings.

**Design notes for when this is built:**
- **Acts as a user:** order rows are per-user (`current_user`). A service token must resolve to a specific
  Spoolwise user/owner — decide whether the token *is* a user or carries an explicit `owner`.
- **Idempotency:** programmatic creates should accept an idempotency key (or dedupe on a client ref) so a
  retry doesn't double-create an order.
- **Leave `/api/orders/pending` (public CORS) untouched** — it stays the only no-auth surface.

## Endpoints — Spoolwise (additions needed there, later)
- Order create/update accepts `model_version_id` per plate/order; snapshots `model_name` + `thumbnail_url`.
- `GET /api/models/usage?version_ids=…` — service-token aggregate feeding Plinth's history (above).
- **Service-token auth path** over the existing `GET /api/filaments` + `POST /api/orders` (Direction 3).

## Cross-cutting rules
- **Auth:** service token header each direction. Not public CORS — usage/cost is private. (Spoolwise's
  existing public `/api/orders/pending` stays as-is; do not route private data through it.)
- **Immutability:** `model_version_id` never changes or is reused. Editing metadata does not mint a new id;
  uploading a new file does.
- **Soft dependency:** no Spoolwise print-time path may hard-require Plinth.

## Open / to decide
- Signed-URL vs CORS download for the STL viewer.
- Whether Plinth also pulls *which filaments* an order used (for "recommended filament" per model) or only
  the aggregate.
- Multi-user / per-user scoping (Spoolwise is per-user; mirror it?).
