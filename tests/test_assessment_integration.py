from datetime import datetime, timedelta
import threading
import time

import models
import pytest
from app import create_app


@pytest.fixture
def quiz_client(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DATABASE", tmp_path / "test.db")
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "TEACHER_REGISTRATION_CODE": "teacher-code"})
    client = app.test_client()
    client.post("/register", data={"name": "Teacher", "email": "teacher@example.com", "password": "password", "role": "teacher", "teacher_code": "teacher-code"})
    client.post("/login", data={"email": "teacher@example.com", "password": "password"})
    client.post("/quiz/create", data={"title": "Quiz", "duration": "5"})
    quiz = models.fetch_one("SELECT id FROM quizzes WHERE title = ?", ("Quiz",))
    for text in ("Question 1", "Question 2"):
        client.post(f"/quiz/{quiz['id']}/questions", data={"question_text": text, "option_a": "A", "option_b": "B", "option_c": "C", "option_d": "D", "correct_answer": "B"})
    client.post(f"/quiz/{quiz['id']}/publish")
    client.get("/logout")
    client.post("/register", data={"name": "Student", "email": "student@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "student@example.com", "password": "password"})
    client.post(f"/quiz/{quiz['id']}/start")
    return client


def test_navigation_preserves_saved_answers(quiz_client):
    attempt = models.fetch_one("SELECT * FROM attempts WHERE status = 'in_progress'")
    question = models.fetch_one("SELECT * FROM questions WHERE quiz_id = ?", (attempt["quiz_id"],))
    response = quiz_client.post(f"/attempt/{attempt['id']}/answer", data={"question_id": question["id"], "selected_option": "B"})
    assert response.json["status"] == "active"
    page = quiz_client.get(f"/attempt/{attempt['id']}")
    assert b'id="previous"' in page.data
    assert b'id="next"' in page.data
    assert b'value="B" checked' in page.data


def test_expired_attempt_is_graded_without_browser(quiz_client):
    from controllers.quiz import start_expiry_worker
    attempt = models.fetch_one("SELECT * FROM attempts WHERE status = 'in_progress'")
    question = models.fetch_one("SELECT * FROM questions WHERE quiz_id = ?", (attempt["quiz_id"],))
    quiz_client.post(f"/attempt/{attempt['id']}/answer", data={"question_id": question["id"], "selected_option": "B"})
    models.execute("UPDATE attempts SET started_at = ? WHERE id = ?", ((datetime.now() - timedelta(minutes=10)).isoformat(), attempt["id"]))
    stop = threading.Event()
    worker = start_expiry_worker(stop)
    try:
        for _ in range(30):
            result = models.fetch_one("SELECT * FROM attempts WHERE id = ?", (attempt["id"],))
            if result["status"] == "submitted":
                break
            time.sleep(0.1)
        assert result["status"] == "submitted"
        assert result["score"] == 1
    finally:
        stop.set()
        worker.join(timeout=3)


def test_question_bank_assessment_uses_same_database(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DATABASE", tmp_path / "bank.db")
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "TEACHER_REGISTRATION_CODE": "teacher-code"})
    client = app.test_client()
    client.post("/register", data={"name": "Teacher", "email": "teacher@example.com", "password": "password", "role": "teacher", "teacher_code": "teacher-code"})
    client.post("/login", data={"email": "teacher@example.com", "password": "password"})
    client.post("/banks", data={"title": "Math", "description": "Practice"})
    bank = models.fetch_one("SELECT * FROM question_banks WHERE title = ?", ("Math",))
    client.post(f"/banks/{bank['id']}/questions", data={"question_text": "What is 2 + 2?", "option_a": "3", "option_b": "4", "option_c": "5", "option_d": "6", "correct_answer": "B"})
    client.post(f"/banks/{bank['id']}/make-available", data={"duration": "1"})
    client.get("/logout")
    client.post("/register", data={"name": "Student", "email": "student@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "student@example.com", "password": "password"})
    page = client.post(f"/banks/{bank['id']}/start", follow_redirects=True)
    assert b"What is 2 + 2?" in page.data
    attempt = models.fetch_one("SELECT * FROM attempts WHERE status = 'in_progress'")
    question = models.fetch_one("SELECT * FROM questions WHERE quiz_id = ?", (attempt["quiz_id"],))
    client.post(f"/attempt/{attempt['id']}/answer", data={"question_id": question["id"], "selected_option": "B"})
    response = client.post(f"/attempt/{attempt['id']}", data={"question_" + str(question["id"]): "B"}, follow_redirects=True)
    assert b"score is 1/1" in response.data
