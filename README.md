# Plinth

> *The shelf your prints come from.*

A personal **library for 3D model files** (`.3mf` / `.stl`) — keep them safe, ordered, searchable,
and versioned, with a print history per model. Companion to **[Spoolwise](../printing_app)** (the
order/cost/stock manager): Plinth owns the *files and catalog*, Spoolwise owns the *orders and money*.

## Why

- **Stop re-uploading.** Today the same `.3mf` is uploaded into Spoolwise on every print. Plinth stores it
  once (parsed on upload) and hands Spoolwise the structured plate data to prefill an order.
- **Per-model profitability.** Plinth has the catalog; Spoolwise has the euros. Together: *"this model
  earned €X across N prints and ate Y kg."* Neither app shows that alone.
- **Version history.** Tweak a model → new version, old ones kept. A past Spoolwise order knows *which
  version* it printed (it pinned the id).

## How it connects (summary — full contract in `docs/integration-spoolwise.md`)

The whole integration surface is one immutable id: **`model_version_id`**, stored on a Spoolwise
plate/order. Both directions are **pull** (no webhooks — keeps each app working when the other is down):

```
Plinth (files · versions · parsed plates · tags · source links)
   ▲  │
   │  └─ Spoolwise OrderForm pulls a model's parsed plates → prefill an order
   │
   └──── Plinth pulls "print history" for a model          ← Spoolwise usage API
```

- **Spoolwise → Plinth:** "Import from library" replaces the local upload; Plinth returns file + parsed
  plates (time / filaments / weights / thumbnails).
- **Plinth → Spoolwise:** each model page shows print count, total filament, cost, last printed — a
  *projection* of Spoolwise orders referencing that `model_version_id`. Plinth stores no order data.

## Status

Pre-spec. The core design is captured in `specs/plinth-core.md`; the cross-app contract in
`docs/integration-spoolwise.md`. **More spec to come from the owner** — see the "Open / to decide"
sections in both. No code yet.

## Stack (locked — mirrors Spoolwise)

**Flask JSON API + MariaDB + React (Vite) SPA** (shadcn/ui + Tailwind, dark-first), disk file storage to
start — same shape as Spoolwise so the workflow and skills carry over. Details in `CLAUDE.md`.

## Brand

Violet primary + gold accent on a deep-indigo field, pulled from the icon — see `brand/` (`plinth-icon.svg`,
`plinth-mark.svg`, `palette.md`).
