from functools import wraps

from flask import Blueprint, render_template, request, redirect
from flask import url_for, flash, session

from models import get_connection

from flask import abort

teacher_bp = Blueprint("teacher", __name__)


def teacher_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))

        if session.get("role") != "teacher":
            flash("Access denied.", "error")
            return redirect(url_for("student.dashboard"))

        return view(*args, **kwargs)

    return wrapped


@teacher_bp.route("/teacher")
@teacher_required
def dashboard():
    db = get_connection()
    try:
        quizzes = db.execute(
            """
            SELECT q.*,
                   (SELECT COUNT(*) FROM questions
                    WHERE quiz_id = q.id) AS question_count
            FROM quizzes q
            WHERE q.teacher_id = ? AND q.bank_id IS NULL
            ORDER BY q.id DESC
            """,
            (session["user_id"],)
        ).fetchall()

        return render_template(
            "teacher_dashboard.html",
            quizzes=quizzes
        )
    finally:
        db.close()


@teacher_bp.route("/quiz/create", methods=["GET", "POST"])
@teacher_required
def create_quiz():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        try:
            duration = int(request.form.get("duration", "0"))
        except (TypeError, ValueError):
            duration = 0

        if not title or duration <= 0:
            flash("Enter a title and a positive duration.", "error")
            return redirect(url_for("teacher.create_quiz"))

        db = get_connection()
        try:
            cursor = db.execute(
                """
                INSERT INTO quizzes
                (title, description, duration, published, teacher_id)
                VALUES (?, ?, ?, 0, ?)
                """,
                (title, description, duration, session["user_id"])
            )
            db.commit()

            quiz_id = cursor.lastrowid
            flash("Quiz created. Add questions before publishing.", "success")
            return redirect(
                url_for("teacher.manage_questions", quiz_id=quiz_id)
            )
        finally:
            db.close()

    return render_template("create_quiz.html")


@teacher_bp.route(
    "/quiz/<int:quiz_id>/questions",
    methods=["GET", "POST"]
)
@teacher_required
def manage_questions(quiz_id):
    db = get_connection()
    try:
        quiz = db.execute(
            """
            SELECT * FROM quizzes
            WHERE id = ? AND teacher_id = ?
            """,
            (quiz_id, session["user_id"])
        ).fetchone()

        if not quiz:
            flash("Quiz not found.", "error")
            return redirect(url_for("teacher.dashboard"))

        if quiz["published"]:
            flash("Published quizzes cannot be modified.", "error")
            return redirect(url_for("teacher.dashboard"))

        if request.method == "POST":
            question_text = request.form.get(
                "question_text", ""
            ).strip()

            options = [
                request.form.get("option_a", "").strip(),
                request.form.get("option_b", "").strip(),
                request.form.get("option_c", "").strip(),
                request.form.get("option_d", "").strip()
            ]

            correct_answer = request.form.get(
                "correct_answer", ""
            ).strip().upper()

            if (
                not question_text
                or not all(options)
                or correct_answer not in ("A", "B", "C", "D")
            ):
                flash("Complete the question and all four options.", "error")
                return redirect(
                    url_for("teacher.manage_questions", quiz_id=quiz_id)
                )

            db.execute(
                """
                INSERT INTO questions
                (quiz_id, question_text, option_a, option_b,
                 option_c, option_d, correct_answer)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz_id, question_text,
                    options[0], options[1],
                    options[2], options[3],
                    correct_answer
                )
            )
            db.commit()

            flash("Question added successfully.", "success")
            return redirect(
                url_for("teacher.manage_questions", quiz_id=quiz_id)
            )

        questions = db.execute(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY id",
            (quiz_id,)
        ).fetchall()

        return render_template(
            "manage_questions.html",
            quiz=quiz,
            questions=questions
        )
    finally:
        db.close()


@teacher_bp.route("/quiz/<int:quiz_id>/publish", methods=["POST"])
@teacher_required
def publish_quiz(quiz_id):
    db = get_connection()
    try:
        quiz = db.execute(
            """
            SELECT * FROM quizzes
            WHERE id = ? AND teacher_id = ?
            """,
            (quiz_id, session["user_id"])
        ).fetchone()

        if not quiz:
            flash("Quiz not found.", "error")
            return redirect(url_for("teacher.dashboard"))

        question_count = db.execute(
            "SELECT COUNT(*) AS total FROM questions WHERE quiz_id = ?",
            (quiz_id,)
        ).fetchone()["total"]

        if quiz["duration"] <= 0 or question_count < 1:
            flash(
                "A quiz needs a positive duration and at least one question.",
                "error"
            )
            return redirect(url_for("teacher.dashboard"))

        db.execute(
            "UPDATE quizzes SET published = 1 WHERE id = ?",
            (quiz_id,)
        )
        db.commit()

        flash("Quiz published successfully.", "success")
        return redirect(url_for("teacher.dashboard"))
    finally:
        db.close()


@teacher_bp.route("/quiz/<int:quiz_id>/report")
@teacher_required
def grade_report(quiz_id):
    db = get_connection()
    try:
        quiz = db.execute("SELECT * FROM quizzes WHERE id = ? AND teacher_id = ?", (quiz_id, session["user_id"])).fetchone()
        if quiz is None:
            flash("Quiz not found.", "error")
            return redirect(url_for("teacher.dashboard"))
        attempts = db.execute("""SELECT u.name, a.score FROM attempts a JOIN users u ON u.id = a.user_id
                                 WHERE a.quiz_id = ? AND a.status = 'submitted' ORDER BY u.name""", (quiz_id,)).fetchall()
        distribution = db.execute("""SELECT score, COUNT(*) AS total FROM attempts WHERE quiz_id = ? AND status = 'submitted'
                                     GROUP BY score ORDER BY score""", (quiz_id,)).fetchall()
        return render_template("grade_report.html", quiz=quiz, attempts=attempts, distribution=distribution)
    finally:
        db.close()

@teacher_bp.route(
    "/quiz/<int:quiz_id>/attempt-limit",
    methods=["POST"]
)
@teacher_required
def set_attempt_limit(quiz_id):
    db = get_connection()

    try:
        quiz = db.execute("""
            SELECT * FROM quizzes
            WHERE id = ? AND teacher_id = ?
            AND bank_id IS NULL
        """, (quiz_id, session["user_id"])).fetchone()

        if quiz is None:
            abort(404)

        value = request.form.get("attempt_limit", "").strip()

        if value == "":
            limit = None
        else:
            try:
                limit = int(value)

                if limit <= 0:
                    raise ValueError

            except ValueError:
                flash("Enter a positive attempt limit.", "error")
                return redirect(url_for("teacher.dashboard"))

        db.execute("""
            UPDATE quizzes
            SET attempt_limit = ?
            WHERE id = ? AND teacher_id = ?
        """, (limit, quiz_id, session["user_id"]))

        db.commit()

        flash("Attempt limit updated.", "success")

        return redirect(url_for("teacher.dashboard"))

    finally:
        db.close()