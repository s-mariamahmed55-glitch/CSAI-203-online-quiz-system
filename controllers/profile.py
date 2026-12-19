from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from models import get_connection

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/profile", methods=["GET", "POST"])
def view_profile():
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    db = get_connection()
    try:
        user = db.execute("SELECT id, name, email, role FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if user is None:
            abort(404)
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if name:
                db.execute("UPDATE users SET name = ? WHERE id = ?", (name, user["id"]))
                db.commit()
                session["name"] = name
                flash("Profile updated.")
                return redirect(url_for("profile.view_profile"))
            flash("Name cannot be empty.")
        return render_template("profile/profile.html", user=user)
    finally:
        db.close()


@profile_bp.route("/results")
def view_results():
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    db = get_connection()
    try:
        user = db.execute("SELECT id, name, email, role FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if user is None:
            abort(404)
        condition = "q.teacher_id = ?" if user["role"] == "teacher" else "a.user_id = ?"
        results = db.execute("""SELECT a.*, q.title AS quiz_title, u.name AS student_name FROM attempts a
                                JOIN quizzes q ON q.id = a.quiz_id JOIN users u ON u.id = a.user_id
                                WHERE """ + condition + " AND a.status != 'in_progress' ORDER BY a.id DESC", (user["id"],)).fetchall()
        return render_template("profile/results.html", user=user, results=results)
    finally:
        db.close()


@profile_bp.route("/results/<int:attempt_id>/feedback", methods=["POST"])
def add_feedback(attempt_id):
    if session.get("role") != "teacher":
        abort(403)
    feedback = request.form.get("feedback", "").strip()
    db = get_connection()
    try:
        attempt = db.execute("""SELECT a.id FROM attempts a JOIN quizzes q ON q.id = a.quiz_id
                                WHERE a.id = ? AND q.teacher_id = ? AND a.status != 'in_progress'""", (attempt_id, session["user_id"])).fetchone()
        if attempt is None:
            abort(404)
        if feedback:
            db.execute("UPDATE attempts SET feedback = ? WHERE id = ?", (feedback, attempt_id))
            db.commit()
            flash("Feedback saved.")
        else:
            flash("Feedback cannot be empty.")
        return redirect(url_for("profile.view_results"))
    finally:
        db.close()


@profile_bp.route("/results/<int:attempt_id>")
def view_result(attempt_id):
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    db = get_connection()
    try:
        attempt = db.execute("""SELECT a.*, q.title FROM attempts a JOIN quizzes q ON q.id = a.quiz_id
                                WHERE a.id = ? AND a.user_id = ? AND a.status = 'submitted'""", (attempt_id, session["user_id"])).fetchone()
        if attempt is None:
            abort(404)
        answers = db.execute("""SELECT q.question_text, q.correct_answer, a.selected_option FROM questions q
                                LEFT JOIN answers a ON a.question_id = q.id AND a.attempt_id = ?
                                WHERE q.quiz_id = ? ORDER BY q.id""", (attempt_id, attempt["quiz_id"])).fetchall()
        return render_template("profile/result_detail.html", attempt=attempt, answers=answers)
    finally:
        db.close()
