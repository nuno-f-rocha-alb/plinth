"""Plinth catalog API — /api/models/*.

U1 scope: CRUD + upload-as-v1. No parse, no Spoolwise, no UI.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

from flask import Blueprint, abort, current_app, jsonify, request, send_from_directory
from sqlalchemy import or_, select
from werkzeug.utils import secure_filename

from .models import Model, ModelTag, ModelVersion, db
from .storage import absolute_path, delete_model_dir, file_kind, save_upload

api_bp = Blueprint("api", __name__, url_prefix="/api")

# Truthy strings the request layer accepts for boolean fields.
_TRUTHY = {"1", "true", "yes", "on"}


def _bool(v) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    return str(v).strip().lower() in _TRUTHY


def _parse_tags(raw) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        items = raw
    else:
        items = str(raw).split(",")
    out, seen = [], set()
    for t in items:
        t = (t or "").strip()
        if not t or t.lower() in seen:
            continue
        seen.add(t.lower())
        out.append(t[:80])
    return out


def _set_tags(model: Model, tags: list[str]) -> None:
    model.tags.clear()
    for t in tags:
        model.tags.append(ModelTag(tag=t))


def _serialize_version(v: ModelVersion) -> dict:
    return {
        "id": v.id,
        "model_id": v.model_id,
        "version_num": v.version_num,
        "filename": v.filename,
        "file_kind": v.file_kind,
        "size_bytes": v.size_bytes,
        "sha256": v.sha256,
        "created_at": v.created_at.isoformat() if v.created_at else None,
    }


def _serialize_model(m: Model, *, include_versions: bool = False) -> dict:
    out = {
        "id": m.id,
        "name": m.name,
        "source_url": m.source_url,
        "author": m.author,
        "license": m.license,
        "category": m.category,
        "notes": m.notes,
        "thumbnail_path": m.thumbnail_path,
        "favorite": bool(m.favorite),
        "tags": sorted(t.tag for t in m.tags),
        "created_at": m.created_at.isoformat() if m.created_at else None,
        "updated_at": m.updated_at.isoformat() if m.updated_at else None,
    }
    if include_versions:
        out["versions"] = [_serialize_version(v) for v in m.versions]
    return out


def _next_version_num(model_id: int) -> int:
    existing = (
        db.session.query(db.func.max(ModelVersion.version_num))
        .filter(ModelVersion.model_id == model_id)
        .scalar()
    )
    return (existing or 0) + 1


def _store_upload(model: Model, file_storage) -> ModelVersion:
    filename = secure_filename(file_storage.filename or "")
    kind = file_kind(filename)
    if not kind:
        abort(400, description="Only .3mf and .stl uploads are accepted.")
    version_num = _next_version_num(model.id)
    rel_path, size, sha = save_upload(
        current_app.config["STORAGE_DIR"],
        model.id,
        version_num,
        file_storage,
        kind,
    )
    version = ModelVersion(
        model_id=model.id,
        version_num=version_num,
        filename=filename,
        file_path=rel_path,
        file_kind=kind,
        size_bytes=size,
        sha256=sha,
    )
    db.session.add(version)
    return version


# ----- routes ---------------------------------------------------------------


@api_bp.post("/models")
def create_model():
    file_storage = request.files.get("file")
    if not file_storage or not file_storage.filename:
        abort(400, description="`file` is required.")
    form = request.form
    raw_name = (form.get("name") or "").strip()
    if not raw_name:
        # Default from filename without extension.
        raw_name = (file_storage.filename.rsplit(".", 1)[0] or "").strip()
    if not raw_name:
        abort(400, description="`name` could not be derived from the upload.")

    model = Model(
        name=raw_name[:255],
        source_url=(form.get("source_url") or None),
        author=(form.get("author") or None),
        license=(form.get("license") or None),
        category=(form.get("category") or None),
        notes=(form.get("notes") or None),
        favorite=_bool(form.get("favorite")),
    )
    _set_tags(model, _parse_tags(form.get("tags")))
    db.session.add(model)
    db.session.flush()  # mint model.id before storing the file

    version = _store_upload(model, file_storage)
    db.session.commit()

    return jsonify({**_serialize_model(model, include_versions=True), "model_version_id": version.id}), 201


@api_bp.get("/models")
def list_models():
    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()
    tag = (request.args.get("tag") or "").strip()
    source = (request.args.get("source") or "").strip()
    favorite_raw = request.args.get("favorite")

    stmt = select(Model)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                Model.name.ilike(like),
                Model.notes.ilike(like),
                Model.author.ilike(like),
            )
        )
    if category:
        stmt = stmt.where(Model.category == category)
    if source:
        stmt = stmt.where(Model.source_url.ilike(f"%{source}%"))
    if tag:
        stmt = stmt.join(ModelTag).where(ModelTag.tag == tag)
    if favorite_raw is not None:
        stmt = stmt.where(Model.favorite == _bool(favorite_raw))
    stmt = stmt.order_by(Model.updated_at.desc())

    rows = db.session.execute(stmt).scalars().unique().all()
    return jsonify([_serialize_model(m) for m in rows])


@api_bp.get("/models/<int:model_id>")
def get_model(model_id: int):
    model = db.session.get(Model, model_id)
    if not model:
        abort(404)
    return jsonify(_serialize_model(model, include_versions=True))


@api_bp.patch("/models/<int:model_id>")
def patch_model(model_id: int):
    model = db.session.get(Model, model_id)
    if not model:
        abort(404)
    data = request.get_json(silent=True) or {}

    if "name" in data:
        new_name = (data.get("name") or "").strip()
        if not new_name:
            abort(400, description="`name` cannot be empty.")
        model.name = new_name[:255]
    for field in ("source_url", "author", "license", "category", "notes"):
        if field in data:
            val = data.get(field)
            setattr(model, field, val if val not in ("", None) else None)
    if "favorite" in data:
        model.favorite = _bool(data.get("favorite"))
    if "tags" in data:
        _set_tags(model, _parse_tags(data.get("tags")))

    model.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(_serialize_model(model, include_versions=True))


@api_bp.delete("/models/<int:model_id>")
def delete_model(model_id: int):
    model = db.session.get(Model, model_id)
    if not model:
        abort(404)
    db.session.delete(model)
    db.session.commit()
    delete_model_dir(current_app.config["STORAGE_DIR"], model_id)
    return ("", 204)


@api_bp.post("/models/<int:model_id>/versions")
def add_version(model_id: int):
    model = db.session.get(Model, model_id)
    if not model:
        abort(404)
    file_storage = request.files.get("file")
    if not file_storage or not file_storage.filename:
        abort(400, description="`file` is required.")
    version = _store_upload(model, file_storage)
    model.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(_serialize_version(version)), 201


@api_bp.get("/models/<int:model_id>/versions/<int:version_id>")
def get_version(model_id: int, version_id: int):
    version = db.session.get(ModelVersion, version_id)
    if not version or version.model_id != model_id:
        abort(404)
    return jsonify(_serialize_version(version))


@api_bp.get("/models/<int:model_id>/versions/<int:version_id>/file")
def get_version_file(model_id: int, version_id: int):
    version = db.session.get(ModelVersion, version_id)
    if not version or version.model_id != model_id:
        abort(404)
    storage_dir = current_app.config["STORAGE_DIR"]
    full = absolute_path(storage_dir, version.file_path)
    if not full.exists():
        abort(404)
    # send_from_directory needs the directory + filename split; we have a rooted layout.
    return send_from_directory(
        os.path.abspath(storage_dir),
        version.file_path,
        as_attachment=True,
        download_name=version.filename,
    )
