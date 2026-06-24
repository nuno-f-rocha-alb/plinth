"""Disk storage helpers.

Files live under STORAGE_DIR/models/{model_id}/v{version_num}_{sha256[:8]}.{ext}
The file_path stored on ModelVersion is RELATIVE to STORAGE_DIR so the row
travels with the volume.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

from werkzeug.datastructures import FileStorage

ALLOWED_EXTS = {"3mf", "stl"}


def file_kind(filename: str) -> str | None:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext if ext in ALLOWED_EXTS else None


def save_upload(
    storage_dir: str,
    model_id: int,
    version_num: int,
    upload: FileStorage,
    ext: str,
) -> tuple[str, int, str]:
    """Stream upload to disk, hash it, return (relative_path, size_bytes, sha256_hex)."""
    model_dir = Path(storage_dir) / "models" / str(model_id)
    model_dir.mkdir(parents=True, exist_ok=True)

    # Two-pass: write to a temp name, hash while writing, rename to final once sha is known.
    tmp_path = model_dir / f"v{version_num}.uploading"
    h = hashlib.sha256()
    size = 0
    try:
        with open(tmp_path, "wb") as f:
            while True:
                chunk = upload.stream.read(1024 * 1024)
                if not chunk:
                    break
                h.update(chunk)
                f.write(chunk)
                size += len(chunk)
        sha = h.hexdigest()

        final_name = f"v{version_num}_{sha[:8]}.{ext}"
        final_path = model_dir / final_name
        os.replace(tmp_path, final_path)
    except BaseException:
        # Don't leave half-written .uploading files behind on disk-full / abort / etc.
        tmp_path.unlink(missing_ok=True)
        raise

    rel = str(Path("models") / str(model_id) / final_name).replace("\\", "/")
    return rel, size, sha


def absolute_path(storage_dir: str, relative_path: str) -> Path:
    return Path(storage_dir) / relative_path


def delete_model_dir(storage_dir: str, model_id: int) -> None:
    model_dir = Path(storage_dir) / "models" / str(model_id)
    if model_dir.exists():
        shutil.rmtree(model_dir, ignore_errors=True)
