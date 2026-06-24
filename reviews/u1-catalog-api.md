# u1-catalog-api — gate record

**Result: PASS** (1 iteration)

## Requirements coverage
| # | Requirement | Status | Evidence |
|---|---|---|---|
| 1 | `POST /api/models` create with file | MET | `test_create_lists_and_gets`, `test_default_name_from_filename` |
| 2 | `GET /api/models` list + search | MET | `test_create_lists_and_gets`, `test_search_q_and_category` |
| 3 | `GET /api/models/{id}` detail | MET | `test_create_lists_and_gets` |
| 4 | `PATCH /api/models/{id}` metadata | MET | `test_patch_metadata_and_favorite`, `test_patch_unknown_field_ignored`, `test_patch_empty_name_rejected` |
| 5 | `DELETE /api/models/{id}` cascade DB + disk | MET | `test_delete_removes_db_and_disk` |
| 6 | `POST /versions` new version | MET | `test_new_version_increments` |
| 7 | `GET /versions/{vid}` metadata | MET | `test_version_404_when_wrong_model` |
| 8 | `GET /versions/{vid}/file` download | MET | `test_file_download_round_trip` |
| 9 | Reject non-.3mf/.stl uploads | MET | `test_reject_unknown_extension` |
| 10 | SHA-256 populated on every version | MET | `test_file_download_round_trip` (sha matches uploaded bytes) |

## Gate commands
- `pytest tests/ -v` → **12 passed, 0 warnings, 0.34s**.
- `coderabbit review --agent -t uncommitted` → iter 1: **2 minor** (storage tmp-cleanup, datetime.utcnow deprecation); iter 2 after fixes: **0 findings**.

## Fixes applied
- `app/storage.py`: try/except around streamed write — unlinks `.uploading` tmp on any exception so failed uploads don't leak files.
- `app/models.py`, `app/api.py`: replaced `datetime.utcnow` with `datetime.now(timezone.utc)` everywhere (introduced `_utcnow` helper on the models module). Cleared all 46 test-suite deprecation warnings.

## Live verify (via Flask test client over real SQLAlchemy + real disk)
All 8 verify steps from `specs/u1-catalog-api.md` exercised by the test suite.
