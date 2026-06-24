"""Catalog API tests — covers the 8 live-verify steps in specs/u1-catalog-api.md."""
from __future__ import annotations

import hashlib
import io
from pathlib import Path


def _upload(client, filename: str = "benchy.3mf", payload: bytes = b"PK\x03\x04dummy-3mf-bytes", **fields):
    """POST /api/models multipart."""
    data = {"file": (io.BytesIO(payload), filename)}
    data.update(fields)
    return client.post("/api/models", data=data, content_type="multipart/form-data")


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_create_lists_and_gets(client):
    r = _upload(client, name="Benchy", tags="boat,benchmark", author="Creality", license="CC-BY")
    assert r.status_code == 201, r.get_data(as_text=True)
    body = r.get_json()
    assert body["id"] > 0
    assert body["model_version_id"] > 0
    assert body["name"] == "Benchy"
    assert sorted(body["tags"]) == ["benchmark", "boat"]
    assert len(body["versions"]) == 1
    assert body["versions"][0]["version_num"] == 1
    assert body["versions"][0]["file_kind"] == "3mf"
    assert body["versions"][0]["sha256"]  # populated

    listing = client.get("/api/models").get_json()
    assert len(listing) == 1
    assert listing[0]["id"] == body["id"]

    detail = client.get(f"/api/models/{body['id']}").get_json()
    assert detail["author"] == "Creality"
    assert detail["license"] == "CC-BY"
    assert len(detail["versions"]) == 1


def test_default_name_from_filename(client):
    r = _upload(client, filename="thing.stl", name="")
    assert r.status_code == 201
    body = r.get_json()
    assert body["name"] == "thing"
    assert body["versions"][0]["file_kind"] == "stl"


def test_patch_metadata_and_favorite(client):
    body = _upload(client, name="Cube").get_json()
    mid = body["id"]
    r = client.patch(
        f"/api/models/{mid}",
        json={"favorite": True, "tags": ["printable", "test"], "notes": "hello"},
    )
    assert r.status_code == 200
    updated = r.get_json()
    assert updated["favorite"] is True
    assert sorted(updated["tags"]) == ["printable", "test"]
    assert updated["notes"] == "hello"

    favs = client.get("/api/models?favorite=true").get_json()
    assert len(favs) == 1


def test_patch_empty_name_rejected(client):
    body = _upload(client, name="Cube").get_json()
    r = client.patch(f"/api/models/{body['id']}", json={"name": "   "})
    assert r.status_code == 400


def test_patch_unknown_field_ignored(client):
    body = _upload(client, name="Cube").get_json()
    r = client.patch(f"/api/models/{body['id']}", json={"forbidden": "x", "name": "Cube2"})
    assert r.status_code == 200
    assert r.get_json()["name"] == "Cube2"


def test_new_version_increments(client):
    body = _upload(client, name="Cube").get_json()
    mid = body["id"]
    r = client.post(
        f"/api/models/{mid}/versions",
        data={"file": (io.BytesIO(b"PK\x03\x04second"), "cube_v2.3mf")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 201
    v2 = r.get_json()
    assert v2["version_num"] == 2

    detail = client.get(f"/api/models/{mid}").get_json()
    assert [v["version_num"] for v in detail["versions"]] == [1, 2]


def test_file_download_round_trip(client, app):
    payload = b"PK\x03\x04abc123-original-bytes"
    body = _upload(client, name="Cube", payload=payload).get_json()
    mid = body["id"]
    vid = body["versions"][0]["id"]

    r = client.get(f"/api/models/{mid}/versions/{vid}/file")
    assert r.status_code == 200
    assert r.data == payload

    # sha256 of stored file matches uploaded payload.
    expected_sha = hashlib.sha256(payload).hexdigest()
    assert body["versions"][0]["sha256"] == expected_sha


def test_delete_removes_db_and_disk(client, app):
    body = _upload(client, name="Cube").get_json()
    mid = body["id"]
    storage = Path(app.config["STORAGE_DIR"]) / "models" / str(mid)
    assert storage.exists()

    r = client.delete(f"/api/models/{mid}")
    assert r.status_code == 204
    assert client.get(f"/api/models/{mid}").status_code == 404
    assert not storage.exists()


def test_reject_unknown_extension(client):
    r = _upload(client, filename="bad.gcode", payload=b"G1 X0 Y0")
    assert r.status_code == 400


def test_search_q_and_category(client):
    _upload(client, name="Benchy", category="benchmarks", tags="boat")
    _upload(client, name="Calibration cube", category="benchmarks")
    _upload(client, name="Dragon", category="figurines", tags="fantasy")

    by_q = client.get("/api/models?q=cube").get_json()
    assert len(by_q) == 1
    assert by_q[0]["name"] == "Calibration cube"

    by_cat = client.get("/api/models?category=benchmarks").get_json()
    assert {m["name"] for m in by_cat} == {"Benchy", "Calibration cube"}

    by_tag = client.get("/api/models?tag=fantasy").get_json()
    assert len(by_tag) == 1
    assert by_tag[0]["name"] == "Dragon"


def test_version_404_when_wrong_model(client):
    body_a = _upload(client, name="A").get_json()
    body_b = _upload(client, name="B").get_json()
    vid_a = body_a["versions"][0]["id"]
    r = client.get(f"/api/models/{body_b['id']}/versions/{vid_a}")
    assert r.status_code == 404
