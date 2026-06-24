from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)

db = SQLAlchemy()


class Model(db.Model):
    __tablename__ = "models"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    source_url = db.Column(db.String(1024), nullable=True)
    author = db.Column(db.String(255), nullable=True)
    license = db.Column(db.String(120), nullable=True)
    category = db.Column(db.String(120), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    thumbnail_path = db.Column(db.String(512), nullable=True)
    favorite = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    versions = db.relationship("ModelVersion", backref="model", cascade="all, delete-orphan", order_by="ModelVersion.version_num")
    tags = db.relationship("ModelTag", backref="model", cascade="all, delete-orphan")


class ModelVersion(db.Model):
    __tablename__ = "model_versions"
    id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.Integer, db.ForeignKey("models.id", ondelete="CASCADE"), nullable=False, index=True)
    version_num = db.Column(db.Integer, nullable=False)
    filename = db.Column(db.String(512), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    file_kind = db.Column(db.String(8), nullable=False)  # '3mf' | 'stl'
    size_bytes = db.Column(db.BigInteger, nullable=False)
    sha256 = db.Column(db.String(64), nullable=False, index=True)
    # Parsed facts (nullable until parse pass completes)
    bbox_json = db.Column(db.Text, nullable=True)
    volume_mm3 = db.Column(db.Float, nullable=True)
    is_multicolor = db.Column(db.Boolean, nullable=False, default=False)
    materials_json = db.Column(db.Text, nullable=True)
    # Auto-extracted print settings (Q9)
    layer_height_mm = db.Column(db.Float, nullable=True)
    infill_pct = db.Column(db.Float, nullable=True)
    support_used = db.Column(db.Boolean, nullable=True)
    nozzle_diameter_mm = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    plates = db.relationship("Plate", backref="version", cascade="all, delete-orphan", order_by="Plate.index")

    __table_args__ = (
        db.UniqueConstraint("model_id", "version_num", name="uq_model_version_num"),
    )


class Plate(db.Model):
    __tablename__ = "plates"
    id = db.Column(db.Integer, primary_key=True)
    version_id = db.Column(db.Integer, db.ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    index = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(255), nullable=True)
    print_time_hours = db.Column(db.Float, nullable=True)
    thumb_path = db.Column(db.String(512), nullable=True)
    filaments_json = db.Column(db.Text, nullable=True)  # [{type, color, used_g, matched}]


class ModelTag(db.Model):
    __tablename__ = "model_tags"
    id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.Integer, db.ForeignKey("models.id", ondelete="CASCADE"), nullable=False, index=True)
    tag = db.Column(db.String(80), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("model_id", "tag", name="uq_model_tag"),
    )
