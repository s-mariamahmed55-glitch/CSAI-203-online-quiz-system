from flask import Blueprint, flash, redirect, url_for, session

from models import get_connection
from controllers.teacher import teacher_required

deletions_bp = Blueprint("deletions", __name__)


def question_in_other_owner_bank(db, question_id, user_id):
    """True when the question sits in a bank that belongs to someone else."""
    row = db.execute(
        """
        SELECT 1
        FROM question_bank_questions qbq
        JOIN question_banks qb ON qb.id = qbq.bank_id
        WHERE qbq.question_id = ? AND qb.owner_id != ?
        LIMIT 1
        """,
        (question_id, user_id)
    ).fetchone()

    return row is not None


def question_has_answers(db, question_id):
    row = db.execute(
        "SELECT 1 FROM answers WHERE question_id = ? LIMIT 1",
        (question_id,)
    ).fetchone()

    return row is not None


def user_owns_question(db, question, user_id):
    if question["quiz_id"] is not None:
        quiz = db.execute(
            "SELECT teacher_id FROM quizzes WHERE id = ?",
            (question["quiz_id"],)
        ).fetchone()

        if quiz is not None and quiz["teacher_id"] == user_id:
            return True

    bank = db.execute(
        """
        SELECT 1
        FROM question_bank_questions qbq
        JOIN question_banks qb ON qb.id = qbq.bank_id
        WHERE qbq.question_id = ? AND qb.owner_id = ?
        LIMIT 1
        """,
        (question["id"], user_id)
    ).fetchone()

    return bank is not None


@deletions_bp.route("/quiz/<int:quiz_id>/delete", methods=["POST"])
@teacher_required
def delete_quiz(quiz_id):
    db = get_connection()
    try:
        quiz = db.execute(
            "SELECT * FROM quizzes WHERE id = ? AND teacher_id = ?",
            (quiz_id, session["user_id"])
        ).fetchone()

        if not quiz:
            flash("Quiz not found or not yours.", "error")
            return redirect(url_for("teacher.dashboard"))

        linked_questions = db.execute(
            "SELECT id FROM questions WHERE quiz_id = ?",
            (quiz_id,)
        ).fetchall()

        for question in linked_questions:
            if question_in_other_owner_bank(
                db, question["id"], session["user_id"]
            ):
                flash(
                    "This quiz has a question that is linked to another "
                    "teacher's bank, so it cannot be deleted.",
                    "error"
                )
                return redirect(url_for("teacher.dashboard"))

        db.execute(
            """
            DELETE FROM answers
            WHERE attempt_id IN (
                SELECT id FROM attempts WHERE quiz_id = ?
            )
            """,
            (quiz_id,)
        )
        db.execute("DELETE FROM attempts WHERE quiz_id = ?", (quiz_id,))
        db.execute(
            """
            DELETE FROM question_bank_questions
            WHERE question_id IN (
                SELECT id FROM questions WHERE quiz_id = ?
            )
            """,
            (quiz_id,)
        )
        db.execute("DELETE FROM questions WHERE quiz_id = ?", (quiz_id,))
        db.execute(
            "DELETE FROM quizzes WHERE id = ? AND teacher_id = ?",
            (quiz_id, session["user_id"])
        )
        db.commit()

        flash("Quiz deleted successfully.", "success")
        return redirect(url_for("teacher.dashboard"))
    finally:
        db.close()


@deletions_bp.route("/question/<int:question_id>/delete", methods=["POST"])
@teacher_required
def delete_question(question_id):
    db = get_connection()
    try:
        question = db.execute(
            "SELECT * FROM questions WHERE id = ?",
            (question_id,)
        ).fetchone()

        if question is None or not user_owns_question(
            db, question, session["user_id"]
        ):
            flash("Question not found or not yours.", "error")
            return redirect(url_for("teacher.dashboard"))

        if question_in_other_owner_bank(
            db, question_id, session["user_id"]
        ):
            flash(
                "This question is linked to another teacher's bank, "
                "so it cannot be deleted.",
                "error"
            )
            return redirect(url_for("teacher.dashboard"))

        if question_has_answers(db, question_id):
            flash(
                "This question has student answers, so it cannot be deleted.",
                "error"
            )
            return redirect(url_for("teacher.dashboard"))

        published = db.execute("SELECT 1 FROM quizzes WHERE id = ? AND published = 1", (question["quiz_id"],)).fetchone()
        if published:
            flash("Published quiz questions cannot be deleted.", "error")
            return redirect(url_for("teacher.dashboard"))

        quiz_id = question["quiz_id"]

        db.execute(
            "DELETE FROM question_bank_questions WHERE question_id = ?",
            (question_id,)
        )
        db.execute("DELETE FROM questions WHERE id = ?", (question_id,))
        db.commit()

        flash("Question deleted successfully.", "success")

        if quiz_id is not None:
            return redirect(
                url_for("teacher.manage_questions", quiz_id=quiz_id)
            )

        return redirect(url_for("banks.manage_banks"))
    finally:
        db.close()


@deletions_bp.route("/banks/<int:bank_id>/delete", methods=["POST"])
@teacher_required
def delete_bank(bank_id):
    db = get_connection()
    try:
        bank = db.execute(
            "SELECT * FROM question_banks WHERE id = ? AND owner_id = ?",
            (bank_id, session["user_id"])
        ).fetchone()

        if not bank:
            flash("Question bank not found or not yours.", "error")
            return redirect(url_for("banks.manage_banks"))

        question_ids = [
            row["question_id"]
            for row in db.execute(
                """
                SELECT question_id FROM question_bank_questions
                WHERE bank_id = ?
                """,
                (bank_id,)
            ).fetchall()
        ]

        for question_id in question_ids:
            if question_in_other_owner_bank(
                db, question_id, session["user_id"]
            ):
                flash(
                    "A question in this bank is also used by another "
                    "teacher, so the bank cannot be deleted.",
                    "error"
                )
                return redirect(url_for("banks.manage_banks"))

        db.execute(
            "DELETE FROM question_bank_questions WHERE bank_id = ?",
            (bank_id,)
        )

        for question_id in question_ids:
            still_used = db.execute(
                """
                SELECT 1 FROM question_bank_questions
                WHERE question_id = ? LIMIT 1
                """,
                (question_id,)
            ).fetchone()

            if still_used is not None or question_has_answers(db, question_id):
                continue

            in_quiz = db.execute(
                "SELECT quiz_id FROM questions WHERE id = ?",
                (question_id,)
            ).fetchone()

            if in_quiz is not None and in_quiz["quiz_id"] is not None:
                continue

            db.execute("DELETE FROM questions WHERE id = ?", (question_id,))

        db.execute(
            "DELETE FROM question_banks WHERE id = ? AND owner_id = ?",
            (bank_id, session["user_id"])
        )
        db.commit()

        flash("Question bank deleted successfully.", "success")
        return redirect(url_for("banks.manage_banks"))
    finally:
        db.close()
