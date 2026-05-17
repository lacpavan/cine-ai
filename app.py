import os

from flask import Flask

from database.db import close_db, init_db
from routes.auth_routes import auth_bp
from routes.movie_routes import movie_bp


def create_app():
    app = Flask(__name__)
    app.config["DATABASE"] = os.environ.get("DATABASE_PATH", "database/cineai.sqlite3")
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "cineai-dev-secret")

    app.register_blueprint(auth_bp)
    app.register_blueprint(movie_bp)
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
