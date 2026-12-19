import time

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from controllers.access import login_required, student_required
from core.database import DatabaseConnection

bank_bp = Blueprint("bank", __name__, url_prefix="/banks")


@bank_bp.route("/", methods=["GET", "POST"])
@login_required
def manage_banks():
    if session.get("role") != "instructor":
        abort(403)
    connection = DatabaseConnection().get_connection()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        duration = request.form.get("duration", default=15, type=int)
        if title and duration and duration > 0:
            connection.execute("INSERT INTO question_banks (instructor_id, title, description, duration) VALUES (?, ?, ?, ?)", (session["user_id"], title, description, duration))
            connection.commit()
            flash("Question bank created successfully.")
        else:
            flash("Enter a title and a positive duration.")
    banks = connection.execute("SELECT *, id AS bank_id FROM question_banks WHERE instructor_id = ?", (session["user_id"],)).fetchall()
    connection.close()
    return render_template("bank/manage_banks.html", banks=banks)


@bank_bp.route("/<int:bank_id>/questions/add", methods=["GET", "POST"])
@login_required
def add_question(bank_id):
    if session.get("role") != "instructor":
        abort(403)
    connection = DatabaseConnection().get_connection()
    bank = connection.execute("SELECT *, id AS bank_id FROM question_banks WHERE id = ? AND instructor_id = ?", (bank_id, session["user_id"])).fetchone()
    if bank is None:
        connection.close()
        abort(404)
    if request.method == "POST":
        question_text = request.form.get("question_text", "").strip()
        options = [request.form.get("option_" + letter, "").strip() for letter in ("a", "b", "c", "d")]
        correct_option = request.form.get("correct_option", "").strip().upper()
        duplicate = connection.execute("SELECT id FROM bank_questions WHERE bank_id = ? AND question_text = ?", (bank_id, question_text)).fetchone()
        if not question_text or not all(options) or correct_option not in ("A", "B", "C", "D"):
            flash("Please fill in the question, all 4 options, and select the correct answer.")
        elif duplicate:
            flash("This question already exists in this question bank.")
        else:
            connection.execute("""INSERT INTO bank_questions (bank_id, question_text, option_a, option_b, option_c, option_d, correct_option)
                                  VALUES (?, ?, ?, ?, ?, ?, ?)""", (bank_id, question_text, *options, correct_option))
            connection.commit()
            flash("Question added successfully.")
    questions = connection.execute("SELECT * FROM bank_questions WHERE bank_id = ?", (bank_id,)).fetchall()
    connection.close()
    return render_template("bank/add_question.html", bank=bank, questions=questions)


@bank_bp.route("/<int:bank_id>/make-available", methods=["POST"])
@login_required
def make_available(bank_id):
    if session.get("role") != "instructor":
        abort(403)
    connection = DatabaseConnection().get_connection()
    bank = connection.execute("SELECT * FROM question_banks WHERE id = ? AND instructor_id = ?", (bank_id, session["user_id"])).fetchone()
    if bank is None:
        connection.close()
        abort(404)
    count = connection.execute("SELECT COUNT(*) FROM bank_questions WHERE bank_id = ?", (bank_id,)).fetchone()[0]
    if count:
        connection.execute("UPDATE question_banks SET available = 1 WHERE id = ?", (bank_id,))
        connection.commit()
        flash("Question bank is available to students.")
    else:
        flash("Add a question before making the bank available.")
    connection.close()
    return redirect(url_for("bank.manage_banks"))


@bank_bp.route("/assessments")
@login_required
@student_required
def list_assessments():
    connection = DatabaseConnection().get_connection()
    banks = connection.execute("SELECT id AS bank_id, title, description, duration FROM question_banks WHERE available = 1").fetchall()
    connection.close()
    return render_template("bank/assessments.html", banks=banks)


@bank_bp.route("/<int:bank_id>/start", methods=["POST"])
@login_required
@student_required
def start_assessment(bank_id):
    connection = DatabaseConnection().get_connection()
    connection.execute("BEGIN IMMEDIATE")
    bank = connection.execute("SELECT * FROM question_banks WHERE id = ? AND available = 1", (bank_id,)).fetchone()
    if bank is None:
        connection.rollback()
        connection.close()
        abort(404)
    active = connection.execute("""SELECT q.id FROM quizzes q JOIN attempts a ON a.quiz_id = q.id
                                   WHERE q.bank_id = ? AND q.assessment_student_id = ? AND a.status = 'active'
                                   ORDER BY a.id DESC LIMIT 1""", (bank_id, session["user_id"])).fetchone()
    if active:
        quiz_id = active["id"]
    else:
        questions = connection.execute("SELECT * FROM bank_questions WHERE bank_id = ?", (bank_id,)).fetchall()
        if not questions:
            connection.rollback()
            connection.close()
            abort(404)
        cursor = connection.execute("INSERT INTO quizzes (title, duration, bank_id, assessment_student_id) VALUES (?, ?, ?, ?)", (bank["title"], bank["duration"], bank_id, session["user_id"]))
        quiz_id = cursor.lastrowid
        for question in questions:
            connection.execute("""INSERT INTO questions (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option)
                                  VALUES (?, ?, ?, ?, ?, ?, ?)""", (quiz_id, question["question_text"], question["option_a"], question["option_b"], question["option_c"], question["option_d"], question["correct_option"]))
        now = time.time()
        cursor = connection.execute("""INSERT INTO attempts (user_id, quiz_id, score, correct_answers, question_count, started_at, deadline, status)
                                       VALUES (?, ?, 0, 0, ?, ?, ?, 'active')""", (session["user_id"], quiz_id, len(questions), now, now + bank["duration"] * 60))
        attempt_id = cursor.lastrowid
        copied_questions = connection.execute("SELECT id FROM questions WHERE quiz_id = ?", (quiz_id,)).fetchall()
        for question in copied_questions:
            connection.execute("INSERT INTO answers (attempt_id, question_id, selected_option) VALUES (?, ?, NULL)", (attempt_id, question["id"]))
    connection.commit()
    connection.close()
    return redirect(url_for("quiz.take_quiz", quiz_id=quiz_id))
