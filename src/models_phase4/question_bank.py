from datetime import datetime
from models import db

class QuestionBank(db.Model):
    __tablename__ = 'QUESTION_BANKS'

    bank_id = db.Column(db.Integer, primary_key=True)
    instructor_id = db.Column(db.Integer, db.ForeignKey('USERS.user_id'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    questions = db.relationship('Question', backref='question_bank', lazy=True)