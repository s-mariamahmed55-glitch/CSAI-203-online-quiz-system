import pytest

import models
from app import create_app


@pytest.fixture
def profile_client(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DATABASE", tmp_path / "profile.db")
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "TEACHER_REGISTRATION_CODE": "teacher-code"})
    client = app.test_client()
    for name, email, role in (("Teacher", "teacher@example.com", "teacher"), ("Student", "student@example.com", "student")):
        client.post("/register", data={"name": name, "email": email, "password": "password", "role": role, "teacher_code": "teacher-code"})
    return client


def login(client, email):
    client.post("/login", data={"email": email, "password": "password"})


def test_profile_page_loads_fr7(profile_client):
    login(profile_client, "student@example.com")
    response = profile_client.get("/profile")
    assert response.status_code == 200
    assert b"student@example.com" in response.data


def test_results_page_loads_fr20(profile_client):
    login(profile_client, "student@example.com")
    response = profile_client.get("/results")
    assert response.status_code == 200
    assert b"Quiz Results" in response.data


def test_feedback_route_exists_fr20(profile_client):
    db = models.get_connection()
    teacher = db.execute("SELECT id FROM users WHERE email = ?", ("teacher@example.com",)).fetchone()[0]
    student = db.execute("SELECT id FROM users WHERE email = ?", ("student@example.com",)).fetchone()[0]
    quiz = db.execute("INSERT INTO quizzes (teacher_id, title, duration, published) VALUES (?, 'Quiz', 5, 1)", (teacher,)).lastrowid
    attempt = db.execute("INSERT INTO attempts (user_id, quiz_id, started_at, status) VALUES (?, ?, '2026-01-01', 'submitted')", (student, quiz)).lastrowid
    db.commit()
    db.close()
    login(profile_client, "teacher@example.com")
    response = profile_client.post(f"/results/{attempt}/feedback", data={"feedback": "Great work"})
    assert response.status_code == 302
    assert models.fetch_one("SELECT feedback FROM attempts WHERE id = ?", (attempt,))["feedback"] == "Great work"
