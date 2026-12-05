from datetime import datetime
from models import db

class Question(db.Model):
    __tablename__ = 'QUESTIONS'

    question_id = db.Column(db.Integer, primary_key=True)
    bank_id = db.Column(db.Integer, db.ForeignKey('QUESTION_BANKS.bank_id'), nullable=True)
    question_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    options = db.relationship('Option', backref='question', cascade='all, delete-orphan', lazy=True)


class Option(db.Model):
    __tablename__ = 'OPTIONS'

    option_id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('QUESTIONS.question_id'), nullable=False)
    option_label = db.Column(db.String(1), nullable=False)  # A, B, C, or D
    option_text = db.Column(db.Text, nullable=False)
    is_correct = db.Column(db.Boolean, default=False, nullable=False)