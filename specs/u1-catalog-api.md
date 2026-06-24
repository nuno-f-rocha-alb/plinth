# u1-catalog-api (UNIT 1 spec)

> Backend-only unit. Catalog CRUD + upload-as-v1 to disk. No parse, no Spoolwise, no UI.
> Derived from `plinth-core.md` v1 — sections **Catalog** + **Files & versions** (minus parse/dup-hash/
> multi-drop which land in later units). Single-user, no auth. Service-token gating deferred to U7.

## Endpoints
| Method | Path | Body | Returns |
|---|---|---|---|
| `POST`   | `/api/models` | multipart: `file` (req, .3mf/.stl), `name`, `source_url`, `author`, `license`, `category`, `notes`, `tags` (csv), `favorite` (bool) | `201 {id, model_version_id, ...}` |
| `GET`    | `/api/models` | query: `q`, `category`, `favorite`, `tag`, `source` | `200 [{id, name, ...}]` |
| `GET`    | `/api/models/{id}` | — | `200 {id, ..., versions:[…], tags:[…]}` |
| `PATCH`  | `/api/models/{id}` | json: any of `name, source_url, author, license, category, notes, favorite, tags[]` | `200 {…updated…}` |
| `DELETE` | `/api/models/{id}` | — | `204` (also deletes files on disk) |
| `POST`   | `/api/models/{id}/versions` | multipart: `file` (req) | `201 {id, version_num, ...}` |
| `GET`    | `/api/models/{id}/versions/{vid}` | — | `200 {id, version_num, ...}` |
| `GET`    | `/api/models/{id}/versions/{vid}/file` | — | streamed file with `Content-Disposition` |

## Rules
- **File kind**: derive from extension (`.3mf` → `3mf`, `.stl` → `stl`). Reject anything else with 400.
- **Naming**: when `name` not provided on create, default to filename without extension.
- **Versioning**: re-upload via `POST /api/models/{id}/versions` → `version_num = max(existing) + 1`.
  Old versions retained. `model_version_id` = `ModelVersion.id` (DB row id, immutable).
- **Storage layout**:
  ```
  $STORAGE_DIR/models/{model_id}/v{version_num}_{sha256[:8]}.{ext}
  ```
  Path stored on `ModelVersion.file_path` (relative to `STORAGE_DIR`).
- **SHA-256**: computed on upload and stored on `ModelVersion.sha256` (column exists). Duplicate-detection
  *warning* logic comes in U5 — U1 just populates the column.
- **Tags**: PATCH `tags: []` replaces the whole set (simple, predictable).
- **DELETE model**: cascades to versions, plates, tags (ORM) **and** removes the on-disk model dir.
- **PATCH on unknown field**: silently ignore (don't 400 — forward-compat).
- **Validation**: 400 for missing/oversize file, unknown extension, empty `name` after default.
  413 falls out of Flask's `MAX_CONTENT_LENGTH`.
- **Concurrency**: single-user, no locks needed. Filesystem writes use `os.replace` for atomicity.

## Out of scope (U1)
- Parse pass + `/plates` endpoint (U3).
- Duplicate-hash *warning* on upload (U5).
- Multi-file drag-drop on the API (U5 — U1 accepts one file per request).
- Spoolwise filament match / print history (U7).
- `/api/models/from-url` (U8).
- Thumbnail upload (deferred to U6 metadata; thumbnail column exists but unused in U1).
- Any UI.

## Definition of done — objective gate
Commands the gate runs:
- `cd C:\Users\nunob\Repositorios\plinth && python -m pytest tests/ -v` → all green.
- `python -c "from app import create_app; create_app()"` → boots without error against SQLite.
- CodeRabbit on the U1 diff → no Critical.
- **Live verify** (backend-only — Flask test client counts because it exercises real routes + real
  SQLAlchemy + real disk writes via a `tmp_path` `STORAGE_DIR`):
  1. POST a small `.3mf` payload → 201, model + v1 created, file on disk.
  2. GET list → returns the new model.
  3. GET detail → includes version 1.
  4. PATCH `{favorite: true, tags: ["foo", "bar"]}` → reflected in next GET.
  5. POST another file under same model → v2 created with `version_num=2`.
  6. GET `/file` for v1 → bytes match what we uploaded.
  7. DELETE model → both versions gone from DB, model dir removed from disk.
  8. Reject `.gcode` extension → 400.

## Test layout
- `tests/conftest.py` — `app` + `client` fixtures, SQLite in-memory, `STORAGE_DIR=tmp_path`.
- `tests/test_models_api.py` — covers the 8 verify steps + edge cases.

## Files touched
- `app/api.py` (new) — blueprint with all the routes.
- `app/storage.py` (new) — `save_upload`, `delete_model_dir`, path helpers.
- `app/__init__.py` — accept optional `test_config`; register `api_bp`.
- `requirements.txt` — add `pytest==8.3.3`.
- `tests/__init__.py`, `tests/conftest.py`, `tests/test_models_api.py` (new).
