from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import db
from models.question_bank import QuestionBank
from models.question import Question, Option

bank_bp = Blueprint('bank', __name__)


@bank_bp.route('/banks', methods=['GET', 'POST'])
def manage_banks():
    instructor_id = session.get('user_id', 1)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()

        if not title:
            flash('Question bank title is required.', 'danger')
            return redirect(url_for('bank.manage_banks'))

        new_bank = QuestionBank(
            instructor_id=instructor_id,
            title=title,
            description=description
        )
        db.session.add(new_bank)
        db.session.commit()
        flash('Question bank created successfully.', 'success')
        return redirect(url_for('bank.manage_banks'))

    banks = QuestionBank.query.filter_by(instructor_id=instructor_id).all()
    return render_template('bank/manage_banks.html', banks=banks)


@bank_bp.route('/banks/<int:bank_id>/questions/add', methods=['GET', 'POST'])
def add_question(bank_id):
    bank = QuestionBank.query.get_or_404(bank_id)

    if request.method == 'POST':
        question_text = request.form.get('question_text', '').strip()
        opt_a = request.form.get('option_a', '').strip()
        opt_b = request.form.get('option_b', '').strip()
        opt_c = request.form.get('option_c', '').strip()
        opt_d = request.form.get('option_d', '').strip()
        correct_label = request.form.get('correct_option', '').strip()

        
        if not question_text or not all([opt_a, opt_b, opt_c, opt_d]) or correct_label not in ['A', 'B', 'C', 'D']:
            flash('Please fill in the question, all 4 options, and select the correct answer.', 'danger')
            return render_template('bank/add_question.html', bank=bank)

        
        duplicate = Question.query.filter_by(bank_id=bank.bank_id, question_text=question_text).first()
        if duplicate:
            flash('This question already exists in this question bank.', 'warning')
            return render_template('bank/add_question.html', bank=bank)

        new_question = Question(bank_id=bank.bank_id, question_text=question_text)
        db.session.add(new_question)
        db.session.flush()  

        options_data = [
            ('A', opt_a),
            ('B', opt_b),
            ('C', opt_c),
            ('D', opt_d)
        ]
        for label, text in options_data:
            db.session.add(Option(
                question_id=new_question.question_id,
                option_label=label,
                option_text=text,
                is_correct=(label == correct_label)
            ))

        db.session.commit()
        flash('Question added successfully.', 'success')
        return redirect(url_for('bank.add_question', bank_id=bank.bank_id))

    return render_template('bank/add_question.html', bank=bank)