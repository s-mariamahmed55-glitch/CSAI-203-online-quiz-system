from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import fetch_one, fetch_all, execute

profile_bp = Blueprint('profile', __name__)


@profile_bp.route('/profile', methods=['GET', 'POST'])
def view_profile():
    user_id = session.get('user_id', 1)
    user = fetch_one("SELECT id, name, email, role FROM users WHERE id = ?", (user_id,))
    if not user:
        return redirect(url_for('index'))

    if request.method == 'POST':
        new_name = request.form.get('name', '').strip()
        if not new_name:
            flash('Name cannot be empty.', 'danger')
            return redirect(url_for('profile.view_profile'))

        execute("UPDATE users SET name = ? WHERE id = ?", (new_name, user_id))
        flash('Profile updated.', 'success')
        return redirect(url_for('profile.view_profile'))

    return render_template('profile/profile.html', user=user)


@profile_bp.route('/results')
def view_results():
    user_id = session.get('user_id', 1)
    user = fetch_one("SELECT id, name, email, role FROM users WHERE id = ?", (user_id,))
    if not user:
        return redirect(url_for('index'))

    if user['role'] == 'teacher':
        results = fetch_all(
            "SELECT a.id, a.score, a.status, a.submitted_at, a.feedback, q.title AS quiz_title, u.name AS student_name "
            "FROM attempts a JOIN quizzes q ON a.quiz_id = q.id JOIN users u ON a.user_id = u.id "
            "WHERE q.teacher_id = ? ORDER BY a.submitted_at DESC",
            (user_id,)
        )
    else:
        results = fetch_all(
            "SELECT a.id, a.score, a.status, a.submitted_at, a.feedback, q.title AS quiz_title, u.name AS student_name "
            "FROM attempts a JOIN quizzes q ON a.quiz_id = q.id JOIN users u ON a.user_id = u.id "
            "WHERE a.user_id = ? ORDER BY a.submitted_at DESC",
            (user_id,)
        )

    return render_template('profile/results.html', user=user, results=results)


@profile_bp.route('/results/<int:attempt_id>/feedback', methods=['POST'])
def add_feedback(attempt_id):
    user_id = session.get('user_id', 1)
    user = fetch_one("SELECT id, role FROM users WHERE id = ?", (user_id,))
    if not user or user['role'] != 'teacher':
        flash('Only teachers can add feedback.', 'danger')
        return redirect(url_for('profile.view_results'))

    feedback = request.form.get('feedback', '').strip()
    if not feedback:
        flash('Feedback cannot be empty.', 'warning')
        return redirect(url_for('profile.view_results'))

    execute("UPDATE attempts SET feedback = ? WHERE id = ?", (feedback, attempt_id))
    flash('Feedback saved.', 'success')
    return redirect(url_for('profile.view_results'))