from datetime import datetime
from models import db

class User(db.Model):
    __tablename__ = 'USERS'

    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'Student' or 'Instructor'
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    question_banks = db.relationship('QuestionBank', backref='instructor', lazy=True)
    quizzes = db.relationship('Quiz', backref='instructor', lazy=True)