"""User persistence operations."""

from models import get_connection


class UserRepository:
    def get_by_email(self, email):
        db = get_connection()
        try:
            return db.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
        finally:
            db.close()

    def create(self, name, email, password_hash, role):
        db = get_connection()
        try:
            cursor = db.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (name, email, password_hash, role),
            )
            db.commit()
            return cursor.lastrowid
        finally:
            db.close()
