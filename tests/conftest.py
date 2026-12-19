import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import models


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test_quiz.db"
    monkeypatch.setattr(models, "DATABASE", database_path)
    from app import create_app
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "TEACHER_REGISTRATION_CODE": "teacher-code"})
    db = models.get_connection()
    teacher = db.execute("INSERT INTO users (name, email, password_hash, role) VALUES ('Teacher', 'seed@example.com', 'unused', 'teacher')").lastrowid
    quiz = db.execute("INSERT INTO quizzes (teacher_id, title, duration, published) VALUES (?, 'Python Basics Quiz', 15, 1)", (teacher,)).lastrowid
    for text in ("Question 1", "Question 2", "Question 3"):
        db.execute("""INSERT INTO questions (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_answer)
                      VALUES (?, ?, 'A', 'B', 'C', 'D', 'B')""", (quiz, text))
    db.commit()
    db.close()
    return app.test_client()


@pytest.fixture
def student(client):
    client.post("/register", data={"name": "Student", "email": "student@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "student@example.com", "password": "password"})
    return client


@pytest.fixture
def attempt(student):
    student.post("/quiz/1/start")
    connection = models.get_connection()
    row = connection.execute("SELECT * FROM attempts WHERE status = 'in_progress'").fetchone()
    questions = connection.execute("SELECT * FROM questions WHERE quiz_id = ? ORDER BY id", (row["quiz_id"],)).fetchall()
    connection.close()
    return row, questions
