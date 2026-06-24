"""Additive ALTER TABLE migrations applied at app startup.

Mirrors Spoolwise's _run_additive_migrations: idempotent column/table adds that
db.create_all() cannot perform on an existing schema. Empty for now — first
column add lands here.
"""
from sqlalchemy import text


def _column_exists(conn, table: str, column: str) -> bool:
    return conn.execute(
        text(
            "SELECT COUNT(*) FROM information_schema.columns "
            "WHERE table_schema = DATABASE() "
            "AND table_name = :t AND column_name = :c"
        ),
        {"t": table, "c": column},
    ).scalar() > 0


def run_additive_migrations(db) -> None:
    with db.engine.connect() as conn:
        # ponytail: empty — first additive migration lands here when a column gets added post-release.
        _ = _column_exists  # keep helper reachable without lint warnings
        conn.commit()
