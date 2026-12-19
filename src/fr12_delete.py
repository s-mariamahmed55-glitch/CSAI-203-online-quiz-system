
from flask import Blueprint, abort, flash, redirect, session, url_for

from models import db
from models.question_bank import QuestionBank
from models.question import Question
from models.quiz import Quiz

fr12_bp = Blueprint("fr12", __name__)


def current_instructor():
    user_id = session.get("user_id")
    if user_id is None:
        abort(401)
    return user_id


def question_is_eligible(question, instructor_id):
    for quiz in question.quizzes:
        if quiz.instructor_id != instructor_id:
            return False
        if (quiz.status or "").strip().lower() == "published":
            return False
    return True


@fr12_bp.route("/banks/<int:bank_id>/delete", methods=["POST"])
def delete_bank(bank_id):
    instructor_id = current_instructor()

    bank = QuestionBank.query.filter_by(
        bank_id=bank_id,
        instructor_id=instructor_id
    ).first_or_404()

    if any(
        not question_is_eligible(question, instructor_id)
        for question in bank.questions
    ):
        abort(409, description="This bank contains protected questions.")

    for question in list(bank.questions):
        db.session.delete(question)

    db.session.delete(bank)
    db.session.commit()

    flash("Question bank deleted successfully.", "success")
    return redirect(url_for("bank.manage_banks"))


@fr12_bp.route("/questions/<int:question_id>/delete", methods=["POST"])
def delete_question(question_id):
    instructor_id = current_instructor()
    question = Question.query.get_or_404(question_id)

    if (
        question.question_bank is None
        or question.question_bank.instructor_id != instructor_id
    ):
        abort(404)

    if not question_is_eligible(question, instructor_id):
        abort(409, description="This question is protected.")

    db.session.delete(question)
    db.session.commit()

    flash("Question deleted successfully.", "success")
    return redirect(
        url_for("bank.add_question",
                bank_id=question.bank_id)
    )


@fr12_bp.route("/quizzes/<int:quiz_id>/delete", methods=["POST"])
def delete_quiz(quiz_id):
    instructor_id = current_instructor()

    quiz = Quiz.query.filter_by(
        quiz_id=quiz_id,
        instructor_id=instructor_id
    ).first_or_404()

    if (quiz.status or "").strip().lower() == "published":
        abort(409, description="Published quizzes cannot be deleted.")

    db.session.delete(quiz)
    db.session.commit()

    flash("Quiz deleted successfully.", "success")
    return redirect(url_for("quiz.list_quizzes"))

