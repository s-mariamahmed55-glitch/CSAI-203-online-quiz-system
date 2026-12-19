from datetime import datetime, timedelta
from functools import wraps

from flask import Blueprint, render_template, request, redirect
from flask import url_for, flash, session

from models import get_connection

quiz_bp = Blueprint("quiz", __name__)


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


def parse_time(value):
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def remaining_seconds(attempt, duration):
    started = parse_time(attempt["started_at"])

    if not started:
        return 0

    end_time = started + timedelta(minutes=duration)
    remaining = (end_time - datetime.now()).total_seconds()

    return max(0, int(remaining))


@quiz_bp.route("/quiz/<int:quiz_id>/start", methods=["POST"])
@student_required
def start_quiz(quiz_id):
    db = get_connection()
    try:
        quiz = db.execute(
            """
            SELECT * FROM quizzes
            WHERE id = ? AND published = 1
            """,
            (quiz_id,)
        ).fetchone()

        if not quiz:
            flash("This quiz is not available.", "error")
            return redirect(url_for("student.dashboard"))

        if quiz["duration"] <= 0:
            flash("This quiz has an invalid duration.", "error")
            return redirect(url_for("student.dashboard"))

        started_at = datetime.now().isoformat(timespec="seconds")

        cursor = db.execute(
            """
            INSERT INTO attempts
            (user_id, quiz_id, started_at, submitted_at, score, status)
            VALUES (?, ?, ?, NULL, 0, 'in_progress')
            """,
            (session["user_id"], quiz_id, started_at)
        )
        db.commit()

        return redirect(
            url_for("quiz.take_quiz", attempt_id=cursor.lastrowid)
        )
    finally:
        db.close()


@quiz_bp.route("/attempt/<int:attempt_id>", methods=["GET", "POST"])
@student_required
def take_quiz(attempt_id):
    db = get_connection()
    try:
        attempt = db.execute(
            """
            SELECT a.*, q.title, q.duration, q.published
            FROM attempts a
            JOIN quizzes q ON q.id = a.quiz_id
            WHERE a.id = ? AND a.user_id = ?
            """,
            (attempt_id, session["user_id"])
        ).fetchone()

        if not attempt:
            flash("Attempt not found.", "error")
            return redirect(url_for("student.dashboard"))

        if not attempt["published"]:
            flash("This quiz is no longer available.", "error")
            return redirect(url_for("student.dashboard"))

        if attempt["status"] != "in_progress":
            flash("This attempt has already been submitted.", "error")
            return redirect(url_for("student.dashboard"))

        seconds_left = remaining_seconds(
            attempt, attempt["duration"]
        )

        if seconds_left <= 0:
            db.execute(
                """
                UPDATE attempts
                SET submitted_at = ?, status = 'expired'
                WHERE id = ?
                """,
                (
                    datetime.now().isoformat(timespec="seconds"),
                    attempt_id
                )
            )
            db.commit()

            flash("Time is over. Your attempt has expired.", "error")
            return redirect(url_for("student.dashboard"))

        questions = db.execute(
            """
            SELECT id, quiz_id, question_text,
                   option_a, option_b, option_c, option_d
            FROM questions
            WHERE quiz_id = ?
            ORDER BY id
            """,
            (attempt["quiz_id"],)
        ).fetchall()

        if request.method == "POST":
            for question in questions:
                selected = request.form.get(
                    f"question_{question['id']}", ""
                ).strip().upper()
                if selected in ("A", "B", "C", "D"):
                    save_answer(db, attempt_id, question["id"], selected)
            score = grade_attempt(db, attempt_id)

            flash(
                f"Quiz submitted. Your score is {score}/{len(questions)}.",
                "success"
            )
            return redirect(url_for("student.dashboard"))

        answers = {row["question_id"]: row["selected_option"] for row in db.execute("SELECT question_id, selected_option FROM answers WHERE attempt_id = ?", (attempt_id,)).fetchall()}
        return render_template(
            "take_quiz.html",
            attempt=attempt,
            questions=questions,
            seconds_left=seconds_left,
            answers=answers
        )
    finally:
        db.close()


@quiz_bp.route("/attempt/<int:attempt_id>/answer", methods=["POST"])
@student_required
def save_selection(attempt_id):
    db = get_connection()
    try:
        attempt = db.execute("""SELECT a.*, q.duration FROM attempts a JOIN quizzes q ON q.id = a.quiz_id
                                WHERE a.id = ? AND a.user_id = ?""", (attempt_id, session["user_id"])).fetchone()
        if attempt is None:
            return jsonify({"error": "Attempt not found"}), 404
        if attempt["status"] != "in_progress":
            return jsonify({"status": "submitted"})
        if remaining_seconds(attempt, attempt["duration"]) <= 0:
            grade_attempt(db, attempt_id)
            return jsonify({"status": "submitted"})
        question_id = request.form.get("question_id", type=int)
        selected = request.form.get("selected_option")
        question = db.execute("SELECT id FROM questions WHERE id = ? AND quiz_id = ?", (question_id, attempt["quiz_id"])).fetchone()
        if question is None or selected not in ("A", "B", "C", "D"):
            return jsonify({"error": "Invalid answer"}), 400
        save_answer(db, attempt_id, question_id, selected)
        db.commit()
        return jsonify({"status": "active"})
    finally:
        db.close()
