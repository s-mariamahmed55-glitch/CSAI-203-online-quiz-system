from functools import wraps

from flask import Blueprint, render_template, redirect, url_for
from flask import request, session, flash

from models import get_connection

from flask import abort

student_bp = Blueprint("student", __name__)


DURATION_OPTIONS = [
    ("any", "Any duration"),
    ("5", "5 minutes"),
    ("10", "10 minutes"),
    ("15", "15 minutes"),
    ("30", "30+ minutes"),
]

DURATION_CONDITIONS = {
    "5": "q.duration = ?",
    "10": "q.duration = ?",
    "15": "q.duration = ?",
    "30": "q.duration >= ?",
}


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
    duration = request.args.get("duration", "any").strip()

    if duration not in DURATION_CONDITIONS and duration != "any":
        duration = "any"

    duration_label = dict(DURATION_OPTIONS)[duration]

    db = get_connection()
    try:
        query = """
            SELECT q.*, u.name AS teacher_name,
                   (SELECT COUNT(*) FROM questions
                    WHERE quiz_id = q.id) AS question_count
            FROM quizzes q
            JOIN users u ON u.id = q.teacher_id
            WHERE q.published = 1
              AND q.bank_id IS NULL
        """
        values = []

        if term:
            query += " AND q.title LIKE ? ESCAPE '\\'"
            values.append(like_pattern(term))

        if duration in DURATION_CONDITIONS:
            query += " AND " + DURATION_CONDITIONS[duration]
            values.append(int(duration))

        quizzes = db.execute(
            query + " ORDER BY q.id DESC",
            tuple(values)
        ).fetchall()

        return render_template(
            "student_dashboard.html",
            quizzes=quizzes,
            term=term,
            duration=duration,
            duration_label=duration_label,
            duration_options=DURATION_OPTIONS,
            filtered=bool(term or duration != "any")
        )
    finally:
        db.close()

@student_bp.route("/quiz/<int:quiz_id>/save", methods=["POST"])
@student_required
def save_quiz(quiz_id):
    db = get_connection()

    try:
        quiz = db.execute("""
            SELECT id FROM quizzes
            WHERE id = ?
            AND published = 1
            AND bank_id IS NULL
        """, (quiz_id,)).fetchone()

        if quiz is None:
            abort(404)

        db.execute("""
            INSERT OR IGNORE INTO saved_quizzes
            (student_id, quiz_id)
            VALUES (?, ?)
        """, (session["user_id"], quiz_id))

        db.commit()

        flash("Quiz saved successfully.", "success")

        return redirect(url_for("student.dashboard"))

    finally:
        db.close()


@student_bp.route("/saved-quizzes")
@student_required
def saved_quizzes():
    db = get_connection()

    try:
        quizzes = db.execute("""
            SELECT q.*
            FROM saved_quizzes s
            JOIN quizzes q ON q.id = s.quiz_id
            WHERE s.student_id = ?
            AND q.published = 1
            AND q.bank_id IS NULL
            ORDER BY s.saved_at DESC
        """, (session["user_id"],)).fetchall()

        return render_template(
            "saved_quizzes.html",
            quizzes=quizzes
        )

    finally:
        db.close()


@student_bp.route("/quiz/<int:quiz_id>/unsave", methods=["POST"])
@student_required
def unsave_quiz(quiz_id):
    db = get_connection()

    try:
        db.execute("""
            DELETE FROM saved_quizzes
            WHERE student_id = ?
            AND quiz_id = ?
        """, (session["user_id"], quiz_id))

        db.commit()

        flash("Quiz removed.", "success")

        return redirect(url_for("student.saved_quizzes"))

    finally:
        db.close()
