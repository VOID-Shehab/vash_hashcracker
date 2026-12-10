"""
Vash Web - Flask application factory
======================================
Wraps the existing CLI logic (vash/identifier.py, cracker.py, encoder.py,
database.py) behind a small, modern web UI. No core logic was changed -
this layer only adds routes, templates and JSON endpoints around it.
"""
from __future__ import annotations

import os

from flask import Flask

import config as brand_config


def create_app() -> Flask:
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config["MAX_CONTENT_LENGTH"] = brand_config.MAX_CONTENT_LENGTH
    app.config["SECRET_KEY"] = os.environ.get("VASH_SECRET_KEY", "dev-secret-change-me")

    # Make brand config available to every template as `brand`.
    @app.context_processor
    def inject_brand():
        return {"brand": brand_config}

    from .routes import bp as main_bp
    app.register_blueprint(main_bp)

    return app
