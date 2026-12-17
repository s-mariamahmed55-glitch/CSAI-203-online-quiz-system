
from flask import (
    Blueprint, render_template,
    session, redirect, url_for, abort
)

from models import get_db


results_bp = Blueprint("results", __name__)


@results_bp.route("/results/<int:attempt_id>")
def show_results(attempt_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    db = get_db()

    result = db.execute("""
        SELECT A.*, Q.title
        FROM QUIZ_ATTEMPTS A
        JOIN QUIZZES Q ON A.quiz_id = Q.quiz_id
        WHERE A.attempt_id = ?
        AND A.student_id = ?
    """, (
        attempt_id,
        session["user_id"]
    )).fetchone()

    if result is None:
        abort(404)

    if result["status"] == "In Progress":
        return redirect(url_for(
            "quiz.show_quiz",
            attempt_id=attempt_id
        ))

    return render_template(
        "results.html",
        result=result
    )
