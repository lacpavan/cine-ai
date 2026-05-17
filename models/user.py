from werkzeug.security import check_password_hash, generate_password_hash

from database.db import get_db


class User:
    @staticmethod
    def find_by_identifier(identifier):
        return get_db().execute(
            """
            SELECT * FROM users
            WHERE username = ? OR email = ?
            """,
            (identifier, identifier),
        ).fetchone()

    @staticmethod
    def create(username, email, password):
        db = get_db()
        db.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (username, email, generate_password_hash(password)),
        )
        db.commit()

    @staticmethod
    def authenticate(identifier, password):
        user = User.find_by_identifier(identifier)
        if not user or not check_password_hash(user["password_hash"], password):
            return None
        return user
