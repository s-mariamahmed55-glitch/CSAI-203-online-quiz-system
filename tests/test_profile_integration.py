import models
import pytest

from app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DATABASE", tmp_path / "test.db")
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "TEACHER_REGISTRATION_CODE": "teacher-code"})
    return app.test_client()


def register(client, name, email, role):
    return client.post("/register", data={"name": name, "email": email, "password": "password", "role": role, "teacher_code": "teacher-code"})


def login(client, email):
    return client.post("/login", data={"email": email, "password": "password"})


def test_profile_shows_user_and_can_update_name(client):
    register(client, "Student", "student@example.com", "student")
    login(client, "student@example.com")
    assert b"student@example.com" in client.get("/profile").data
    client.post("/profile", data={"name": "Updated Student"})
    assert b"Updated Student" in client.get("/profile").data


def test_feedback_requires_quiz_owner(client):
    register(client, "Teacher", "teacher@example.com", "teacher")
    register(client, "Other", "other@example.com", "teacher")
    register(client, "Student", "student@example.com", "student")
    db = models.get_connection()
    teacher = db.execute("SELECT id FROM users WHERE email = ?", ("teacher@example.com",)).fetchone()[0]
    student = db.execute("SELECT id FROM users WHERE email = ?", ("student@example.com",)).fetchone()[0]
    quiz = db.execute("INSERT INTO quizzes (teacher_id, title, duration, published) VALUES (?, 'Quiz', 10, 1)", (teacher,)).lastrowid
    attempt = db.execute("INSERT INTO attempts (user_id, quiz_id, started_at, status) VALUES (?, ?, '2026-01-01', 'submitted')", (student, quiz)).lastrowid
    db.commit()
    db.close()
    login(client, "other@example.com")
    assert client.post(f"/results/{attempt}/feedback", data={"feedback": "Wrong owner"}).status_code == 404
    client.get("/logout")
    login(client, "teacher@example.com")
    assert client.post(f"/results/{attempt}/feedback", data={"feedback": "Good work"}).status_code == 302
    client.get("/logout")
    login(client, "student@example.com")
    assert b"Good work" in client.get("/results").data
