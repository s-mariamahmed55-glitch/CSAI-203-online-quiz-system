
from flask import (
    Blueprint, render_template, request,
    jsonify, redirect, url_for, session, abort
)
from datetime import datetime, timezone, timedelta

from models import get_db, get_utc_now


quiz_bp = Blueprint("quiz", __name__)


def get_attempt(attempt_id):
    db = get_db()

    return db.execute("""
        SELECT A.*, Q.title, Q.duration_minutes
        FROM QUIZ_ATTEMPTS A
        JOIN QUIZZES Q ON A.quiz_id = Q.quiz_id
        WHERE A.attempt_id = ?
        AND A.student_id = ?
    """, (attempt_id, session["user_id"])).fetchone()


def seconds_remaining(attempt):
    started_at = datetime.fromisoformat(attempt["started_at"])

    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)

    deadline = started_at + timedelta(
        minutes=attempt["duration_minutes"]
    )

    now = datetime.now(timezone.utc)

    return max(0, int((deadline - now).total_seconds()))


def submit_and_grade(attempt_id):
    db = get_db()

    # Lock the database for this transaction so two submissions
    # cannot grade the same attempt at the same time.
    db.execute("BEGIN IMMEDIATE")

    attempt = db.execute("""
        SELECT A.*, Q.duration_minutes
        FROM QUIZ_ATTEMPTS A
        JOIN QUIZZES Q ON A.quiz_id = Q.quiz_id
        WHERE A.attempt_id = ?
        AND A.student_id = ?
    """, (attempt_id, session["user_id"])).fetchone()

    if attempt is None:
        db.rollback()
        abort(404)

    if attempt["status"] != "In Progress":
        db.commit()
        return

    questions = db.execute("""
        SELECT QQ.question_id,
               SUM(CASE WHEN O.is_correct = 1 THEN 1 ELSE 0 END)
               AS correct_options
        FROM QUIZ_QUESTIONS QQ
        LEFT JOIN OPTIONS O
            ON O.question_id = QQ.question_id
        WHERE QQ.quiz_id = ?
        GROUP BY QQ.question_id
    """, (attempt["quiz_id"],)).fetchall()

    # Each question must have exactly four options and one correct answer.
    for question in questions:
        option_count = db.execute("""
            SELECT COUNT(*) AS total
            FROM OPTIONS
            WHERE question_id = ?
        """, (question["question_id"],)).fetchone()["total"]

        if option_count != 4 or question["correct_options"] != 1:
            db.rollback()
            abort(500, description="Invalid question configuration")

    correct_options = {}

    for question in questions:
        correct_option = db.execute("""
            SELECT option_id
            FROM OPTIONS
            WHERE question_id = ? AND is_correct = 1
        """, (question["question_id"],)).fetchone()

        correct_options[question["question_id"]] = correct_option["option_id"]

    answers = db.execute("""
        SELECT question_id, selected_option_id
        FROM STUDENT_ANSWERS
        WHERE attempt_id = ?
    """, (attempt_id,)).fetchall()

    correct_count = 0

    for answer in answers:
        if correct_options.get(answer["question_id"]) == answer["selected_option_id"]:
            correct_count += 1

    total_questions = len(questions)
    incorrect_count = total_questions - correct_count

    db.execute("""
        UPDATE QUIZ_ATTEMPTS
        SET status = 'Submitted',
            submitted_at = ?,
            score = ?,
            correct_count = ?,
            incorrect_count = ?
        WHERE attempt_id = ?
        AND status = 'In Progress'
    """, (
        get_utc_now(),
        correct_count,
        correct_count,
        incorrect_count,
        attempt_id
    ))

    db.commit()


@quiz_bp.route("/quiz/<int:attempt_id>")
def show_quiz(attempt_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") != "Student":
        abort(403)

    db = get_db()
    attempt = get_attempt(attempt_id)

    if attempt is None:
        abort(404)

    if attempt["status"] != "In Progress":
        return redirect(url_for(
            "results.show_results",
            attempt_id=attempt_id
        ))

    remaining = seconds_remaining(attempt)

    if remaining <= 0:
        submit_and_grade(attempt_id)
        return redirect(url_for(
            "results.show_results",
            attempt_id=attempt_id
        ))

    questions = db.execute("""
        SELECT Q.question_id, Q.question_text,
               QQ.question_order
        FROM QUIZ_QUESTIONS QQ
        JOIN QUESTIONS Q ON Q.question_id = QQ.question_id
        WHERE QQ.quiz_id = ?
        ORDER BY QQ.question_order
    """, (attempt["quiz_id"],)).fetchall()

    question_data = []

    for question in questions:
        options = db.execute("""
            SELECT option_id, option_label, option_text
            FROM OPTIONS
            WHERE question_id = ?
            ORDER BY option_label
        """, (question["question_id"],)).fetchall()

        if len(options) != 4:
            abort(500, description="Each question must have four options")

        saved_answer = db.execute("""
            SELECT selected_option_id
            FROM STUDENT_ANSWERS
            WHERE attempt_id = ? AND question_id = ?
        """, (
            attempt_id,
            question["question_id"]
        )).fetchone()

        question_data.append({
            "question": question,
            "options": options,
            "selected": (
                saved_answer["selected_option_id"]
                if saved_answer else None
            )
        })

    return render_template(
        "quiz.html",
        attempt=attempt,
        questions=question_data,
        remaining_seconds=remaining
    )


@quiz_bp.route("/quiz/<int:attempt_id>/answer", methods=["POST"])
def save_answer(attempt_id):
    if "user_id" not in session:
        return jsonify({"error": "Login required"}), 401

    if session.get("role") != "Student":
        return jsonify({"error": "Not allowed"}), 403

    db = get_db()
    attempt = get_attempt(attempt_id)

    if attempt is None:
        return jsonify({"error": "Attempt not found"}), 404

    if attempt["status"] != "In Progress":
        return jsonify({"error": "Attempt already submitted"}), 403

    data = request.get_json(silent=True) or {}

    question_id = data.get("question_id")
    option_id = data.get("option_id")

    if not question_id or not option_id:
        return jsonify({"error": "Missing answer data"}), 400

    try:
        question_id = int(question_id)
        option_id = int(option_id)
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid answer data"}), 400

    if seconds_remaining(attempt) <= 0:
        submit_and_grade(attempt_id)
        return jsonify({"error": "Time expired"}), 403

    valid_question = db.execute("""
        SELECT 1
        FROM QUIZ_QUESTIONS
        WHERE quiz_id = ? AND question_id = ?
    """, (attempt["quiz_id"], question_id)).fetchone()

    valid_option = db.execute("""
        SELECT 1
        FROM OPTIONS
        WHERE option_id = ? AND question_id = ?
    """, (option_id, question_id)).fetchone()

    if not valid_question or not valid_option:
        return jsonify({"error": "Invalid question or option"}), 400

    db.execute("""
        INSERT INTO STUDENT_ANSWERS (
            attempt_id, question_id,
            selected_option_id, answered_at
        )
        VALUES (?, ?, ?, ?)
        ON CONFLICT(attempt_id, question_id)
        DO UPDATE SET
            selected_option_id = excluded.selected_option_id,
            answered_at = excluded.answered_at
    """, (
        attempt_id,
        question_id,
        option_id,
        get_utc_now()
    ))

    db.commit()

    return jsonify({"message": "Answer saved successfully"})


@quiz_bp.route("/quiz/<int:attempt_id>/submit", methods=["POST"])
def submit_quiz(attempt_id):
    if "user_id" not in session:
        return jsonify({"error": "Login required"}), 401

    if session.get("role") != "Student":
        return jsonify({"error": "Not allowed"}), 403

    attempt = get_attempt(attempt_id)

    if attempt is None:
        return jsonify({"error": "Attempt not found"}), 404

    submit_and_grade(attempt_id)

    return jsonify({
        "message": "Quiz submitted",
        "redirect_url": url_for(
            "results.show_results",
            attempt_id=attempt_id
        )
    })


import csv
import io
from flask import Response
from repositories.quiz_repository import QuizRepository
from repositories.attempt_repository import AttemptRepository


@quiz_bp.route("/quizzes/<int:quiz_id>/export-grades")
def export_grades(quiz_id):
    user_id = session.get("user_id")
    user_role = session.get("role")
    if not user_id:
        abort(401)

    if (user_role or "").lower() != "instructor":
        abort(403)

    quiz_repo = QuizRepository()
    quiz = quiz_repo.get_by_id(quiz_id)
    if not quiz:
        abort(404)

    if quiz.instructor_id is not None and quiz.instructor_id != user_id:
        abort(403)

    attempt_repo = AttemptRepository()
    grades = attempt_repo.get_grades_for_quiz(quiz_id)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Student Name", "Submitted Score", "Correct Answers", "Question Count"])
    for row in grades:
        writer.writerow([
            row["student_name"],
            row["score"],
            row["correct_answers"],
            row["question_count"],
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=quiz_{quiz_id}_grades.csv"
        },
    )