"""Quiz persistence operations."""

from models import get_connection


class QuizRepository:
    def get_by_id(self, quiz_id):
        db = get_connection()
        try:
            return db.execute(
                "SELECT * FROM quizzes WHERE id = ?", (quiz_id,)
            ).fetchone()
        finally:
            db.close()

    def get_owned_by(self, quiz_id, teacher_id):
        db = get_connection()
        try:
            return db.execute(
                """
                SELECT * FROM quizzes
                WHERE id = ? AND teacher_id = ?
                """,
                (quiz_id, teacher_id),
            ).fetchone()
        finally:
            db.close()
