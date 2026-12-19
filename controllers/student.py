from functools import wraps

from flask import Blueprint, render_template, redirect, url_for
from flask import request, session, flash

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


def like_pattern(term):
    """Turn a search term into a LIKE pattern, escaping % and _ ."""
    escaped = (
        term.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
    )
    return f"%{escaped}%"


@student_bp.route("/student")
@student_required
def dashboard():
    term = request.args.get("q", "").strip()

    db = get_connection()
    try:
        base_query = """
            SELECT q.*, u.name AS teacher_name,
                   (SELECT COUNT(*) FROM questions
                    WHERE quiz_id = q.id) AS question_count
            FROM quizzes q
            JOIN users u ON u.id = q.teacher_id
            WHERE q.published = 1
        """

        if term:
            quizzes = db.execute(
                base_query + " AND q.title LIKE ? ESCAPE '\\' ORDER BY q.id DESC",
                (like_pattern(term),)
            ).fetchall()
        else:
            quizzes = db.execute(
                base_query + " ORDER BY q.id DESC"
            ).fetchall()
            WHERE q.published = 1 AND q.bank_id IS NULL
            ORDER BY q.id DESC
            """
        ).fetchall()

        return render_template(
            "student_dashboard.html",
            quizzes=quizzes,
            term=term
        )
    finally:
        db.close()
