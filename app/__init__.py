import os
import secrets
from pathlib import Path

from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__)
    default_database = Path(__file__).resolve().parent.parent / "db" / "league.sqlite3"
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE_PATH=os.environ.get("DATABASE_PATH", str(default_database)),
        LEAGUE_ADMIN_USERNAME=os.environ.get("LEAGUE_ADMIN_USERNAME", ""),
        LEAGUE_ADMIN_PASSWORD=os.environ.get("LEAGUE_ADMIN_PASSWORD", ""),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "").lower() in {
            "1", "true", "yes",
        },
    )
    if test_config:
        app.config.update(test_config)

    from app.database import close_db, init_db

    with app.app_context():
        init_db()

    app.teardown_appcontext(close_db)

    from app.views import bp

    app.register_blueprint(bp)
    return app


app = create_app()
