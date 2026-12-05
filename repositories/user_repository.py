from core.database import DatabaseConnection
from models.user import User


class UserRepository:
    def create(self, name, email, password_hash, role):
        connection = DatabaseConnection().get_connection()
        cursor = connection.cursor()
        cursor.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                       (name, email, password_hash, role))
        connection.commit()
        user_id = cursor.lastrowid
        connection.close()
        return user_id

    def get_by_email(self, email):
        connection = DatabaseConnection().get_connection()
        row = connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        connection.close()
        return User(**dict(row)) if row else None
