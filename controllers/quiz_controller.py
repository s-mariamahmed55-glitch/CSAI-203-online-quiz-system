from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from controllers.access import login_required, student_required
from repositories.repository_factory import RepositoryFactory

quiz_bp = Blueprint("quiz", __name__, url_prefix="/quizzes")


@quiz_bp.route("/")
@login_required
@student_required
def list_quizzes():
    quizzes = RepositoryFactory.get_repository("quiz").get_all()
    return render_template("quiz/list.html", quizzes=quizzes)


@quiz_bp.route("/<int:quiz_id>", methods=["GET", "POST"])
@login_required
@student_required
def take_quiz(quiz_id):
    quiz_repo = RepositoryFactory.get_repository("quiz")
    quiz = quiz_repo.get_by_id(quiz_id)
    questions = quiz_repo.get_questions(quiz_id)
    if quiz is None:
        abort(404)

    if request.method == "POST":
        submitted_answers = {}
        correct_answers = 0
        for question in questions:
            selected_option = request.form.get("question_" + str(question.id))
            submitted_answers[question.id] = selected_option
            if selected_option == question.correct_option:
                correct_answers += 1

        attempt_id = RepositoryFactory.get_repository("attempt").create(
            session["user_id"], quiz.id, correct_answers, correct_answers,
            len(questions), submitted_answers
        )
        return redirect(url_for("result.view_result", attempt_id=attempt_id))

    return render_template("quiz/take.html", quiz=quiz, questions=questions)
