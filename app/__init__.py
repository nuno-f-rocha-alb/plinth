import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS

from .api import api_bp
from .migrations import run_additive_migrations
from .models import db

load_dotenv()


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)

    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://plinth:plinth@127.0.0.1:3308/plinth?charset=utf8mb4",
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_UPLOAD_MB", "256")) * 1024 * 1024
    app.config["STORAGE_DIR"] = os.getenv("STORAGE_DIR", "/data/storage")
    app.config["SPOOLWISE_FILAMENTS_URL"] = os.getenv("SPOOLWISE_FILAMENTS_URL", "")
    app.config["SPOOLWISE_USAGE_URL"] = os.getenv("SPOOLWISE_USAGE_URL", "")
    app.config["SPOOLWISE_SERVICE_TOKEN"] = os.getenv("SPOOLWISE_SERVICE_TOKEN", "")
    app.config["PLINTH_SERVICE_TOKEN"] = os.getenv("PLINTH_SERVICE_TOKEN", "")

    if test_config:
        app.config.update(test_config)

    # Dev-only CORS — Vite (:5173) hits Flask (:5001). Service-token routes are
    # protected by token check, not by origin.
    CORS(app, resources={r"/api/*": {"origins": ["http://127.0.0.1:5173", "http://localhost:5173"]}})

    db.init_app(app)

    with app.app_context():
        db.create_all()
        run_additive_migrations(db)

    os.makedirs(app.config["STORAGE_DIR"], exist_ok=True)

    app.register_blueprint(api_bp)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok")

    return app
