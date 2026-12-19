import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.database import DatabaseConnection


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test_quiz.db"
    monkeypatch.setenv("QUIZ_SAMPLE_DURATION", "15")

    def get_test_connection(self):
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(DatabaseConnection, "get_connection", get_test_connection)
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture
def student(client):
    client.post("/register", data={"name": "Student", "email": "student@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "student@example.com", "password": "password"})
    return client


@pytest.fixture
def attempt(student):
    student.get("/quizzes/1")
    connection = DatabaseConnection().get_connection()
    row = connection.execute("SELECT * FROM attempts WHERE status = 'active'").fetchone()
    questions = connection.execute("SELECT * FROM questions WHERE quiz_id = ? ORDER BY id", (row["quiz_id"],)).fetchall()
    connection.close()
    return row, questions
