import models
import pytest

from app import create_app


@pytest.fixture
def teacher(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "DATABASE", tmp_path / "test.db")
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "TEACHER_REGISTRATION_CODE": "teacher-code"})
    client = app.test_client()
    client.post("/register", data={"name": "Teacher", "email": "teacher@example.com", "password": "password", "role": "teacher", "teacher_code": "teacher-code"})
    client.post("/login", data={"email": "teacher@example.com", "password": "password"})
    return client


def test_edit_owned_draft_and_reject_published_quiz(teacher):
    teacher.post("/quiz/create", data={"title": "Quiz", "duration": "5"})
    db = models.get_connection()
    quiz = db.execute("SELECT * FROM quizzes WHERE title = 'Quiz'").fetchone()
    db.close()
    response = teacher.post(f"/instructor/quizzes/{quiz['id']}/edit", data={"title": "Updated", "duration_minutes": "10"})
    assert response.status_code == 302
    db = models.get_connection()
    updated = db.execute("SELECT * FROM quizzes WHERE id = ?", (quiz["id"],)).fetchone()
    assert updated["title"] == "Updated"
    assert updated["duration"] == 10
    db.execute("UPDATE quizzes SET published = 1 WHERE id = ?", (quiz["id"],))
    db.commit()
    db.close()
    assert teacher.post(f"/instructor/quizzes/{quiz['id']}/edit", data={"title": "Blocked", "duration_minutes": "3"}).status_code == 403
