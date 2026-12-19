import math
import time

from flask import Blueprint, abort, jsonify, redirect, render_template, request, session, url_for

from controllers.access import login_required, student_required
from repositories.repository_factory import RepositoryFactory

quiz_bp = Blueprint("quiz", __name__, url_prefix="/quizzes")


@quiz_bp.route("/")
@login_required
@student_required
def list_quizzes():
    quizzes = RepositoryFactory.get_repository("quiz").get_all()
    attempts = RepositoryFactory.get_repository("attempt").get_submitted_for_student(session["user_id"])
    return render_template("quiz/list.html", quizzes=quizzes, attempts=attempts)


@quiz_bp.route("/<int:quiz_id>", methods=["GET", "POST"])
@login_required
@student_required
def take_quiz(quiz_id):
    quiz_repo = RepositoryFactory.get_repository("quiz")
    quiz = quiz_repo.get_by_id(quiz_id, session["user_id"])
    questions = quiz_repo.get_questions(quiz_id)
    if quiz is None:
        abort(404)

    attempt_repo = RepositoryFactory.get_repository("attempt")
    attempt = attempt_repo.get_or_start(session["user_id"], quiz.id, quiz_repo.get_duration(quiz.id), questions)
    if time.time() >= attempt["deadline"]:
        attempt_repo.save_answers(attempt["id"], session["user_id"], {}, submit=True)
        return redirect(url_for("result.view_result", attempt_id=attempt["id"]))
    if request.method == "POST":
        answers = {question.id: request.form.get("question_" + str(question.id)) for question in questions}
        attempt_repo.save_answers(attempt["id"], session["user_id"], answers, submit=True)
        return redirect(url_for("result.view_result", attempt_id=attempt["id"]))
    answers = attempt_repo.get_answers(attempt["id"])
    remaining = max(0, math.ceil(attempt["deadline"] - time.time()))
    return render_template("quiz/take.html", quiz=quiz, questions=questions, answers=answers, attempt=attempt, remaining=remaining)


@quiz_bp.route("/attempt/<int:attempt_id>/answer", methods=["POST"])
@login_required
@student_required
def save_answer(attempt_id):
    question_id = request.form.get("question_id", type=int)
    selected = request.form.get("selected_option")
    if question_id is None or selected not in ("A", "B", "C", "D"):
        return jsonify({"error": "Invalid answer"}), 400
    status = RepositoryFactory.get_repository("attempt").save_answers(attempt_id, session["user_id"], {question_id: selected})
    if status is None:
        return jsonify({"error": "Attempt not found"}), 404
    return jsonify({"status": status, "result_url": url_for("result.view_result", attempt_id=attempt_id)})


@quiz_bp.route("/attempt/<int:attempt_id>/submit", methods=["POST"])
@login_required
@student_required
def submit_attempt(attempt_id):
    answers = {}
    for key in request.form:
        if key.startswith("question_") and key[9:].isdigit():
            answers[int(key[9:])] = request.form.get(key)
    status = RepositoryFactory.get_repository("attempt").save_answers(attempt_id, session["user_id"], answers, submit=True)
    if status is None:
        abort(404)
    return redirect(url_for("result.view_result", attempt_id=attempt_id))
