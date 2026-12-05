from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, abort, current_app
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, timezone, timedelta
import sqlite3

from models import get_connection, fetch_one, fetch_all, execute

controller = Blueprint("main", __name__)


def login_required(role=None):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("main.login"))

            if role and session.get("role") != role:
                abort(403)

            return function(*args, **kwargs)
        return wrapper
    return decorator


def get_owned_quiz(quiz_id):
    return fetch_one(
        "SELECT * FROM quizzes WHERE id=? AND teacher_id=?",
        (quiz_id, session["user_id"])
    )


def remaining_seconds(attempt):
    started = datetime.fromisoformat(attempt["started_at"])
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)

    quiz = fetch_one(
        "SELECT duration FROM quizzes WHERE id=?",
        (attempt["quiz_id"],)
    )

    deadline = started + timedelta(minutes=quiz["duration"])
    now = datetime.now(timezone.utc)
    return max(0, int((deadline - now).total_seconds()))


def finish_attempt(attempt_id, status, score=0):
    execute(
        """UPDATE attempts
           SET status=?, score=?, submitted_at=?
           WHERE id=? AND status='in_progress'""",
        (
            status,
            score,
            datetime.now(timezone.utc).isoformat(),
            attempt_id
        )
    )


@controller.route("/")
def index():
    return render_template("index.html")


@controller.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "student")
        teacher_code = request.form.get("teacher_code", "")

        if not name or not email or len(password) < 6:
            flash("Please enter valid information. Password must be at least 6 characters.")
            return redirect(url_for("main.register"))

        if role not in ("student", "teacher"):
            flash("Invalid account type.")
            return redirect(url_for("main.register"))

        if role == "teacher":
            expected_code = current_app.config["TEACHER_REGISTRATION_CODE"]
            if not expected_code or teacher_code != expected_code:
                flash("Invalid teacher registration code.")
                return redirect(url_for("main.register"))

        try:
            execute(
                """INSERT INTO users (name, email, password_hash, role)
                   VALUES (?, ?, ?, ?)""",
                (
                    name,
                    email,
                    generate_password_hash(password),
                    role
                )
            )
            flash("Account created. Please log in.")
            return redirect(url_for("main.login"))

        except sqlite3.IntegrityError:
            flash("This email is already registered.")

    return render_template("register.html")


@controller.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = fetch_one(
            "SELECT * FROM users WHERE email=?",
            (email,)
        )

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "teacher":
                return redirect(url_for("main.teacher_dashboard"))

            return redirect(url_for("main.student_dashboard"))

        flash("Incorrect email or password.")

    return render_template("login.html")


@controller.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.index"))


# FR13: Instructor dashboard
@controller.route("/teacher")
@login_required("teacher")
def teacher_dashboard():
    quizzes = fetch_all(
        """SELECT q.*,
           (SELECT COUNT(*) FROM questions WHERE quiz_id=q.id)
           AS question_count
           FROM quizzes q
           WHERE teacher_id=?
           ORDER BY id DESC""",
        (session["user_id"],)
    )

    return render_template(
        "teacher_dashboard.html",
        quizzes=quizzes
    )


# FR4: Create quiz with duration
@controller.route("/quiz/create", methods=["GET", "POST"])
@login_required("teacher")
def create_quiz():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        try:
            duration = int(request.form.get("duration", "0"))
        except ValueError:
            duration = 0

        if not title:
            flash("Quiz title is required.")
            return redirect(url_for("main.create_quiz"))

        if duration <= 0:
            flash("Duration must be a positive number of minutes.")
            return redirect(url_for("main.create_quiz"))

        quiz_id = execute(
            """INSERT INTO quizzes
               (teacher_id, title, description, duration)
               VALUES (?, ?, ?, ?)""",
            (session["user_id"], title, description, duration)
        )

        flash("Quiz created. Add questions before publishing.")
        return redirect(
            url_for("main.manage_questions", quiz_id=quiz_id)
        )

    return render_template("create_quiz.html")


# FR13: Manage questions before publishing
@controller.route("/quiz/<int:quiz_id>/questions", methods=["GET", "POST"])
@login_required("teacher")
def manage_questions(quiz_id):
    quiz = get_owned_quiz(quiz_id)

    if not quiz:
        abort(404)

    if quiz["published"]:
        flash("Published quizzes cannot be modified.")
        return redirect(url_for("main.teacher_dashboard"))

    if request.method == "POST":
        question_text = request.form.get("question_text", "").strip()
        options = [
            request.form.get("option_a", "").strip(),
            request.form.get("option_b", "").strip(),
            request.form.get("option_c", "").strip(),
            request.form.get("option_d", "").strip()
        ]
        correct = request.form.get("correct_answer", "")

        if not question_text or not all(options):
            flash("Please fill in the question and all four options.")
            return redirect(
                url_for("main.manage_questions", quiz_id=quiz_id)
            )

        if correct not in ("A", "B", "C", "D"):
            flash("Choose a valid correct answer.")
            return redirect(
                url_for("main.manage_questions", quiz_id=quiz_id)
            )

        execute(
            """INSERT INTO questions
               (quiz_id, question_text, option_a, option_b,
                option_c, option_d, correct_answer)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (quiz_id, question_text, *options, correct)
        )

        flash("Question added successfully.")

    questions = fetch_all(
        "SELECT * FROM questions WHERE quiz_id=?",
        (quiz_id,)
    )

    return render_template(
        "manage_questions.html",
        quiz=quiz,
        questions=questions
    )


# FR13: Publish quiz
@controller.route("/quiz/<int:quiz_id>/publish", methods=["POST"])
@login_required("teacher")
def publish_quiz(quiz_id):
    quiz = get_owned_quiz(quiz_id)

    if not quiz:
        abort(404)

    question_count = fetch_one(
        "SELECT COUNT(*) AS total FROM questions WHERE quiz_id=?",
        (quiz_id,)
    )["total"]

    if question_count < 1:
        flash("Add at least one question before publishing.")
        return redirect(url_for("main.teacher_dashboard"))

    if quiz["duration"] <= 0:
        flash("Quiz duration must be positive.")
        return redirect(url_for("main.teacher_dashboard"))

    execute(
        "UPDATE quizzes SET published=1 WHERE id=? AND teacher_id=?",
        (quiz_id, session["user_id"])
    )

    flash("Quiz published successfully.")
    return redirect(url_for("main.teacher_dashboard"))


# FR14: Student dashboard
@controller.route("/student")
@login_required("student")
def student_dashboard():
    quizzes = fetch_all(
        """SELECT q.*,
           (SELECT COUNT(*) FROM questions WHERE quiz_id=q.id)
           AS question_count
           FROM quizzes q
           WHERE published=1
           ORDER BY id DESC"""
    )

    return render_template(
        "student_dashboard.html",
        quizzes=quizzes
    )


# FR14: Start quiz attempt
@controller.route("/quiz/<int:quiz_id>/start", methods=["POST"])
@login_required("student")
def start_quiz(quiz_id):
    quiz = fetch_one(
        "SELECT * FROM quizzes WHERE id=? AND published=1",
        (quiz_id,)
    )

    if not quiz:
        abort(404)

    question_count = fetch_one(
        "SELECT COUNT(*) AS total FROM questions WHERE quiz_id=?",
        (quiz_id,)
    )["total"]

    if question_count < 1:
        flash("This quiz has no questions.")
        return redirect(url_for("main.student_dashboard"))

    attempt_id = execute(
        """INSERT INTO attempts (user_id, quiz_id, started_at)
           VALUES (?, ?, ?)""",
        (
            session["user_id"],
            quiz_id,
            datetime.now(timezone.utc).isoformat()
        )
    )

    return redirect(
        url_for("main.take_quiz", attempt_id=attempt_id)
    )


# FR4 + FR14: Take and submit quiz
@controller.route("/attempt/<int:attempt_id>", methods=["GET", "POST"])
@login_required("student")
def take_quiz(attempt_id):
    attempt = fetch_one(
        """SELECT a.*, q.title, q.duration
           FROM attempts a
           JOIN quizzes q ON q.id=a.quiz_id
           WHERE a.id=? AND a.user_id=? AND q.published=1""",
        (attempt_id, session["user_id"])
    )

    if not attempt:
        abort(404)

    if attempt["status"] != "in_progress":
        flash("This attempt is already finished.")
        return redirect(url_for("main.student_dashboard"))

    seconds_left = remaining_seconds(attempt)

    if seconds_left <= 0:
        finish_attempt(attempt_id, "expired")
        flash("Time is over. Your attempt has expired.")
        return redirect(url_for("main.student_dashboard"))

    questions = fetch_all(
        "SELECT * FROM questions WHERE quiz_id=?",
        (attempt["quiz_id"],)
    )

    if request.method == "POST":
        score = 0

        # Recheck time on the server; browser timer is not trusted.
        if remaining_seconds(attempt) <= 0:
            finish_attempt(attempt_id, "expired")
            flash("Time is over. Your attempt has expired.")
            return redirect(url_for("main.student_dashboard"))

        for question in questions:
            answer = request.form.get(
                f"question_{question['id']}", ""
            )
            if answer == question["correct_answer"]:
                score += 1

        finish_attempt(attempt_id, "submitted", score)

        flash(f"Quiz submitted. Your score: {score}/{len(questions)}")
        return redirect(url_for("main.student_dashboard"))

    return render_template(
        "take_quiz.html",
        attempt=attempt,
        questions=questions,
        seconds_left=seconds_left
    )
