import os

from app import create_app

app = create_app()


def _debug_enabled() -> bool:
    return (os.getenv("FLASK_DEBUG") or "0").strip().lower() in ("1", "true", "yes", "on")


if __name__ == "__main__":
    # FLASK_DEBUG must be explicit — Werkzeug's interactive debugger is an RCE vector.
    app.run(host="0.0.0.0", port=5001, debug=_debug_enabled())
