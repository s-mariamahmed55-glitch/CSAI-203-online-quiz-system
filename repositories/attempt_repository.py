import time

from core.database import DatabaseConnection
from models.attempt import Attempt


class AttemptRepository:
    def submit_expired(self):
        connection = DatabaseConnection().get_connection()
        rows = connection.execute("SELECT id, user_id FROM attempts WHERE status = 'active' AND deadline <= ?", (time.time(),)).fetchall()
        connection.close()
        for row in rows:
            self.save_answers(row["id"], row["user_id"], {}, submit=True)

    def get_or_start(self, user_id, quiz_id, duration, questions):
        connection = DatabaseConnection().get_connection()
        connection.execute("BEGIN IMMEDIATE")
        attempt = connection.execute("SELECT * FROM attempts WHERE user_id = ? AND quiz_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1", (user_id, quiz_id)).fetchone()
        if attempt is None:
            now = time.time()
            cursor = connection.execute("""INSERT INTO attempts (user_id, quiz_id, score, correct_answers, question_count, started_at, deadline, status)
                                           VALUES (?, ?, 0, 0, ?, ?, ?, 'active')""", (user_id, quiz_id, len(questions), now, now + duration * 60))
            for question in questions:
                connection.execute("INSERT INTO answers (attempt_id, question_id, selected_option) VALUES (?, ?, NULL)", (cursor.lastrowid, question.id))
            attempt = connection.execute("SELECT * FROM attempts WHERE id = ?", (cursor.lastrowid,)).fetchone()
        connection.commit()
        connection.close()
        return attempt

    def save_answers(self, attempt_id, user_id, answers, submit=False):
        connection = DatabaseConnection().get_connection()
        connection.execute("BEGIN IMMEDIATE")
        attempt = connection.execute("SELECT * FROM attempts WHERE id = ? AND user_id = ?", (attempt_id, user_id)).fetchone()
        if attempt is None:
            connection.rollback()
            connection.close()
            return None
        if attempt["status"] != "active":
            connection.commit()
            connection.close()
            return "submitted"
        expired = time.time() >= attempt["deadline"]
        if not expired:
            for question_id, selected_option in answers.items():
                if selected_option in ("A", "B", "C", "D"):
                    connection.execute("""UPDATE answers SET selected_option = ? WHERE attempt_id = ? AND question_id = ?
                                          AND question_id IN (SELECT id FROM questions WHERE quiz_id = ?)""", (selected_option, attempt_id, question_id, attempt["quiz_id"]))
        if submit or expired:
            score = connection.execute("""SELECT COUNT(*) FROM answers a JOIN questions q ON q.id = a.question_id
                                          WHERE a.attempt_id = ? AND a.selected_option = q.correct_option""", (attempt_id,)).fetchone()[0]
            connection.execute("UPDATE attempts SET score = ?, correct_answers = ?, status = 'submitted' WHERE id = ?", (score, score, attempt_id))
        connection.commit()
        connection.close()
        return "submitted" if submit or expired else "active"

    def get_answers(self, attempt_id):
        connection = DatabaseConnection().get_connection()
        rows = connection.execute("SELECT question_id, selected_option FROM answers WHERE attempt_id = ?", (attempt_id,)).fetchall()
        connection.close()
        return {row["question_id"]: row["selected_option"] for row in rows}

    def get_submitted_for_student(self, user_id):
        connection = DatabaseConnection().get_connection()
        rows = connection.execute("""SELECT a.id, a.score, a.question_count, q.title FROM attempts a
                                     JOIN quizzes q ON q.id = a.quiz_id WHERE a.user_id = ? AND a.status = 'submitted'
                                     ORDER BY a.id DESC""", (user_id,)).fetchall()
        connection.close()
        return rows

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
        row = connection.execute("""SELECT id, user_id, quiz_id, score, correct_answers, question_count FROM attempts
                                    WHERE id = ? AND user_id = ? AND status = 'submitted'""", (attempt_id, user_id)).fetchone()
        connection.close()
        return Attempt(**dict(row)) if row else None
