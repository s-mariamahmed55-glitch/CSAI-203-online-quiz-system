from datetime import datetime
from models import db

quiz_questions = db.Table(
    'QUIZ_QUESTIONS',
    db.Column('quiz_id', db.Integer, db.ForeignKey('QUIZZES.quiz_id'), primary_key=True),
    db.Column('question_id', db.Integer, db.ForeignKey('QUESTIONS.question_id'), primary_key=True),
    db.Column('question_order', db.Integer, nullable=False, default=1)
)

class Quiz(db.Model):
    __tablename__ = 'QUIZZES'

    quiz_id = db.Column(db.Integer, primary_key=True)
    instructor_id = db.Column(db.Integer, db.ForeignKey('USERS.user_id'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False, default=15)
    status = db.Column(db.String(20), nullable=False, default='Draft')  # Draft = Unpublished
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    published_at = db.Column(db.DateTime, nullable=True)

    questions = db.relationship('Question', secondary=quiz_questions, backref='quizzes', lazy=True)