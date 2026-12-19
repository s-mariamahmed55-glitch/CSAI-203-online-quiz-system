from datetime import datetime, timedelta
from functools import wraps
import math
import threading

from flask import Blueprint, render_template, request, redirect
from flask import url_for, flash, session, jsonify

from models import get_connection

from patterns.singleton import GradingService
from patterns.strategy import MultipleChoiceStrategy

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

    return max(0, math.ceil(remaining))


def save_answer(db, attempt_id, question_id, selected):
    existing = db.execute("SELECT id FROM answers WHERE attempt_id = ? AND question_id = ?", (attempt_id, question_id)).fetchone()
    if existing:
        db.execute("UPDATE answers SET selected_option = ? WHERE id = ?", (selected, existing["id"]))
    else:
        db.execute("INSERT INTO answers (attempt_id, question_id, selected_option) VALUES (?, ?, ?)", (attempt_id, question_id, selected))


def grade_attempt(db, attempt_id):
    answers = db.execute("""
        SELECT q.correct_answer, a.selected_option
        FROM attempts t
        JOIN questions q ON q.quiz_id = t.quiz_id
        LEFT JOIN answers a
            ON a.question_id = q.id
            AND a.attempt_id = t.id
        WHERE t.id = ?
    """, (attempt_id,)).fetchall()

    score = GradingService().grade(
        answers,
        MultipleChoiceStrategy()
    )

    db.execute("""
        UPDATE attempts
        SET submitted_at = ?, score = ?, status = 'submitted'
        WHERE id = ? AND status = 'in_progress'
    """, (
        datetime.now().isoformat(timespec="seconds"),
        score,
        attempt_id
    ))

    db.commit()
    return score


def submit_expired_attempts():
    db = get_connection()
    try:
        db.execute("BEGIN IMMEDIATE")
        attempts = db.execute("""SELECT a.*, q.duration FROM attempts a JOIN quizzes q ON q.id = a.quiz_id
                                 WHERE a.status = 'in_progress'""").fetchall()
        for attempt in attempts:
            if remaining_seconds(attempt, attempt["duration"]) <= 0:
                grade_attempt(db, attempt["id"])
                db.execute("BEGIN IMMEDIATE")
        db.commit()
    finally:
        db.close()


def start_expiry_worker(stop_event):
    def check_attempts():
        while not stop_event.is_set():
            try:
                submit_expired_attempts()
            except Exception as error:
                print("Could not check expired attempts:", error)
            stop_event.wait(1)
    worker = threading.Thread(target=check_attempts, daemon=True)
    worker.start()
    return worker


@quiz_bp.route("/quiz/<int:quiz_id>/start", methods=["POST"])
@student_required
def start_quiz(quiz_id):
    db = get_connection()
    try:
        db.execute("BEGIN IMMEDIATE")
        quiz = db.execute(
            """
            SELECT * FROM quizzes
            WHERE id = ? AND published = 1
            AND (bank_id IS NULL OR assessment_student_id = ?)
            """,
            (quiz_id, session["user_id"])
        ).fetchone()

        if not quiz:
            flash("This quiz is not available.", "error")
            return redirect(url_for("student.dashboard"))

        if quiz["duration"] <= 0:
            flash("This quiz has an invalid duration.", "error")
            return redirect(url_for("student.dashboard"))

        active = db.execute("SELECT id FROM attempts WHERE user_id = ? AND quiz_id = ? AND status = 'in_progress' ORDER BY id DESC LIMIT 1", (session["user_id"], quiz_id)).fetchone()
        if active:
            return redirect(url_for("quiz.take_quiz", attempt_id=active["id"]))
        completed_attempts = db.execute("""
            SELECT COUNT(*) FROM attempts
            WHERE user_id = ?
            AND quiz_id = ?
            AND status IN ('submitted', 'expired')
        """, (
            session["user_id"],
            quiz_id
        )).fetchone()[0]

        if (
            quiz["attempt_limit"] is not None
            and completed_attempts >= quiz["attempt_limit"]
        ):
            flash("You have reached the attempt limit.", "error")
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
        db.execute("BEGIN IMMEDIATE")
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
            grade_attempt(db, attempt_id)
            flash("Time is over. Your attempt was submitted.", "error")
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
        db.execute("BEGIN IMMEDIATE")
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
