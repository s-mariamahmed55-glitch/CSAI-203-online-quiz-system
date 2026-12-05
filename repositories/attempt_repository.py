from core.database import DatabaseConnection
from models.attempt import Attempt


class AttemptRepository:
    def create(self, user_id, quiz_id, score, correct_answers, question_count, submitted_answers):
        connection = DatabaseConnection().get_connection()
        cursor = connection.cursor()
        cursor.execute("""INSERT INTO attempts (user_id, quiz_id, score, correct_answers, question_count)
                          VALUES (?, ?, ?, ?, ?)""",
                       (user_id, quiz_id, score, correct_answers, question_count))
        attempt_id = cursor.lastrowid
        for question_id, selected_option in submitted_answers.items():
            cursor.execute("INSERT INTO answers (attempt_id, question_id, selected_option) VALUES (?, ?, ?)",
                           (attempt_id, question_id, selected_option))
        connection.commit()
        connection.close()
        return attempt_id

    def get_for_student(self, attempt_id, user_id):
        connection = DatabaseConnection().get_connection()
        row = connection.execute("SELECT * FROM attempts WHERE id = ? AND user_id = ?", (attempt_id, user_id)).fetchone()
        connection.close()
        return Attempt(**dict(row)) if row else None
