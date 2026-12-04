from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import db
from models.quiz import Quiz
from models.question import Question
from models.question_bank import QuestionBank

quiz_bp = Blueprint('quiz', __name__)


@quiz_bp.route('/quizzes/create', methods=['GET', 'POST'])
def create_quiz():
    instructor_id = session.get('user_id', 1)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        duration = request.form.get('duration_minutes', 15, type=int)
        selected_ids = request.form.getlist('question_ids')

        if not title:
            flash('Quiz title is required.', 'danger')
            return redirect(url_for('quiz.create_quiz'))

        if not selected_ids:
            flash('Please select at least one question for the quiz.', 'danger')
            return redirect(url_for('quiz.create_quiz'))

        new_quiz = Quiz(
            instructor_id=instructor_id,
            title=title,
            duration_minutes=duration if duration and duration > 0 else 15,
            status='Draft'
        )

        questions = Question.query.filter(Question.question_id.in_(selected_ids)).all()
        new_quiz.questions.extend(questions)

        db.session.add(new_quiz)
        db.session.commit()
        flash('Quiz created and saved as Draft (Unpublished).', 'success')
        return redirect(url_for('quiz.list_quizzes'))

    banks = QuestionBank.query.filter_by(instructor_id=instructor_id).all()
    return render_template('quiz/create_quiz.html', banks=banks)


@quiz_bp.route('/quizzes')
def list_quizzes():
    instructor_id = session.get('user_id', 1)
    quizzes = Quiz.query.filter_by(instructor_id=instructor_id).all()
    return render_template('quiz/list_quizzes.html', quizzes=quizzes)