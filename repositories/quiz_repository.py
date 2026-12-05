from core.database import DatabaseConnection
from models.quiz import Question, Quiz


class QuizRepository:
    def get_all(self):
        connection = DatabaseConnection().get_connection()
        rows = connection.execute("SELECT * FROM quizzes").fetchall()
        connection.close()
        return [Quiz(**dict(row)) for row in rows]

    def get_by_id(self, quiz_id):
        connection = DatabaseConnection().get_connection()
        row = connection.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
        connection.close()
        return Quiz(**dict(row)) if row else None

    def get_questions(self, quiz_id):
        connection = DatabaseConnection().get_connection()
        rows = connection.execute("SELECT * FROM questions WHERE quiz_id = ?", (quiz_id,)).fetchall()
        connection.close()
        return [Question(**dict(row)) for row in rows]
