"""Attempt reporting queries.

Only submitted attempts are grade-report data.  In-progress and expired
attempts intentionally remain absent from every report/export query.
"""

from models import get_connection


class AttemptRepository:
    def get_grades_for_quiz(self, quiz_id):
        db = get_connection()
        try:
            return db.execute(
                """
                SELECT u.name, a.score, a.submitted_at
                FROM attempts AS a
                JOIN users AS u ON u.id = a.user_id
                WHERE a.quiz_id = ? AND a.status = 'submitted'
                ORDER BY u.name ASC, a.id ASC
                """,
                (quiz_id,),
            ).fetchall()
        finally:
            db.close()

    def get_score_distribution(self, quiz_id):
        db = get_connection()
        try:
            return db.execute(
                """
                SELECT score, COUNT(*) AS total
                FROM attempts
                WHERE quiz_id = ? AND status = 'submitted'
                GROUP BY score
                ORDER BY score
                """,
                (quiz_id,),
            ).fetchall()
        finally:
            db.close()
