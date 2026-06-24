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

### §1 — Stack locked + brand
- **Stack:** locked to mirror Spoolwise — Flask JSON API + MariaDB (startup `ALTER TABLE` migrations) +
  React/Vite SPA (shadcn/ui + Tailwind, dark-first), disk file storage to start. So the journal/flow/
  CodeRabbit/graphify workflow and the shadcn component patterns transfer 1:1.
- **Brand:** icon = a faceted gold gem on a violet isometric plinth in a deep-indigo rounded square
  (`brand/plinth-icon.svg`; transparent mark `brand/plinth-mark.svg`). Palette **derived from the icon** —
  violet `#6E4BFF` primary, gold `#FFB23E` accent, indigo field, lavender surface — written as shadcn CSS
  variables (light/dark) in `brand/palette.md`. Decision: two-hue identity (violet + gold) only; distinct
  from Spoolwise so the apps read as a suite without clashing.
