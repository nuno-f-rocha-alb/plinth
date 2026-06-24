"""Pytest fixtures: fresh Flask app + SQLite in-memory DB + tmp_path STORAGE_DIR per test."""
from __future__ import annotations

import pytest

from app import create_app
from app.models import db


@pytest.fixture
def app(tmp_path):
    test_config = {
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "STORAGE_DIR": str(tmp_path),
        "TESTING": True,
        "MAX_CONTENT_LENGTH": 16 * 1024 * 1024,
    }
    flask_app = create_app(test_config=test_config)
    yield flask_app
    # SQLite in-memory dies with the connection; nothing to clean.
    with flask_app.app_context():
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()
