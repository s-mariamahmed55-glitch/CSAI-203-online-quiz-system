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


def parse_duration(value, label, errors):
    """Read one duration field. Returns an int or None, and records errors."""
    text = (value or "").strip()

    if not text:
        return None

    try:
        number = int(text)
    except ValueError:
        errors.append(f"{label} must be a whole number of minutes.")
        return None

    if number < 0:
        errors.append(f"{label} cannot be negative.")
        return None

    return number


def duration_text(minimum, maximum):
    if minimum is not None and maximum is not None:
        return f"between {minimum} and {maximum} minutes"
    if minimum is not None:
        return f"of {minimum} minutes or more"
    return f"of {maximum} minutes or less"


@student_bp.route("/student")
@student_required
def dashboard():
    term = request.args.get("q", "").strip()
    raw_min = request.args.get("min_duration", "")
    raw_max = request.args.get("max_duration", "")

    errors = []
    minimum = parse_duration(raw_min, "Minimum duration", errors)
    maximum = parse_duration(raw_max, "Maximum duration", errors)

    if minimum is not None and maximum is not None and minimum > maximum:
        errors.append("Minimum duration cannot be greater than maximum duration.")
        minimum = None
        maximum = None

    quizzes = []

    if not errors:
        db = get_connection()
        try:
            query = """
                SELECT q.*, u.name AS teacher_name,
                       (SELECT COUNT(*) FROM questions
                        WHERE quiz_id = q.id) AS question_count
                FROM quizzes q
                JOIN users u ON u.id = q.teacher_id
                WHERE q.published = 1
            """
            values = []

            if term:
                query += " AND q.title LIKE ? ESCAPE '\\'"
                values.append(like_pattern(term))

            if minimum is not None:
                query += " AND q.duration >= ?"
                values.append(minimum)

            if maximum is not None:
                query += " AND q.duration <= ?"
                values.append(maximum)

            query += " ORDER BY q.id DESC"

            quizzes = db.execute(query, tuple(values)).fetchall()
        finally:
            db.close()

    return render_template(
        "student_dashboard.html",
        quizzes=quizzes,
        term=term,
        min_duration="" if minimum is None else minimum,
        max_duration="" if maximum is None else maximum,
        raw_min=raw_min,
        raw_max=raw_max,
        errors=errors,
        duration_label=duration_text(minimum, maximum),
        filtered=bool(term or minimum is not None or maximum is not None)
    )
