from flask import Blueprint, abort, render_template, session

from controllers.access import login_required, student_required
from repositories.repository_factory import RepositoryFactory

result_bp = Blueprint("result", __name__, url_prefix="/results")


@result_bp.route("/<int:attempt_id>")
@login_required
@student_required
def view_result(attempt_id):
    attempt = RepositoryFactory.get_repository("attempt").get_for_student(attempt_id, session["user_id"])
    if attempt is None:
        abort(404)
    quiz = RepositoryFactory.get_repository("quiz").get_by_id(attempt.quiz_id, session["user_id"])
    return render_template("results.html", attempt=attempt, quiz=quiz)
