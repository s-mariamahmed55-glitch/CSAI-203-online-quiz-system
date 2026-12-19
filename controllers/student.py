from functools import wraps

from flask import Blueprint, render_template, redirect, url_for
from flask import session, flash

from models import get_connection

student_bp = Blueprint("student", __name__)


def student_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))

        if session.get("role") != "student":
            flash("Students only.", "error")
            return redirect(url_for("teacher.dashboard"))

        return view(*args, **kwargs)

    return wrapped


@student_bp.route("/student")
@student_required
def dashboard():
    db = get_connection()
    try:
        quizzes = db.execute(
            """
            SELECT q.*, u.name AS teacher_name,
                   (SELECT COUNT(*) FROM questions
                    WHERE quiz_id = q.id) AS question_count
            FROM quizzes q
            JOIN users u ON u.id = q.teacher_id
            WHERE q.published = 1 AND q.bank_id IS NULL
            ORDER BY q.id DESC
            """
        ).fetchall()

        return render_template(
            "student_dashboard.html",
            quizzes=quizzes
        )
    finally:
        db.close()
