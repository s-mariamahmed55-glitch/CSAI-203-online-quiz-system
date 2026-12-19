from core.database import DatabaseConnection
from models.quiz import Question, Quiz


class QuizRepository:
    def get_duration(self, quiz_id):
        connection = DatabaseConnection().get_connection()
        row = connection.execute("SELECT duration FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
        connection.close()
        return row["duration"] if row else None

    def get_all(self):
        connection = DatabaseConnection().get_connection()
        rows = connection.execute("SELECT id, title FROM quizzes WHERE bank_id IS NULL").fetchall()
        connection.close()
        return [Quiz(**dict(row)) for row in rows]

    def get_by_id(self, quiz_id, user_id=None):
        connection = DatabaseConnection().get_connection()
        row = connection.execute("SELECT id, title FROM quizzes WHERE id = ? AND (bank_id IS NULL OR assessment_student_id = ?)", (quiz_id, user_id)).fetchone()
        connection.close()
        return Quiz(**dict(row)) if row else None

    def get_questions(self, quiz_id):
        connection = DatabaseConnection().get_connection()
        rows = connection.execute("SELECT * FROM questions WHERE quiz_id = ?", (quiz_id,)).fetchall()
        connection.close()
        return [Question(**dict(row)) for row in rows]
