import models
import pytest

from app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_file = tmp_path / "test.db"
    monkeypatch.setattr(models, "DATABASE", database_file)

    models.initialize_database()

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "TEACHER_REGISTRATION_CODE": "test-teacher-code"
    })

    with app.test_client() as client:
        yield client


def register(client, name, email, role, teacher_code=""):
    return client.post("/register", data={
        "name": name,
        "email": email,
        "password": "password123",
        "role": role,
        "teacher_code": teacher_code
    }, follow_redirects=True)


def login(client, email):
    return client.post("/login", data={
        "email": email,
        "password": "password123"
    }, follow_redirects=True)


def create_quiz(client, duration="10"):
    return client.post("/quiz/create", data={
        "title": "Test Quiz",
        "description": "Testing Phase 4",
        "duration": duration
    }, follow_redirects=True)


def add_question(client, quiz_id):
    return client.post(f"/quiz/{quiz_id}/questions", data={
        "question_text": "What is 2 + 2?",
        "option_a": "3",
        "option_b": "4",
        "option_c": "5",
        "option_d": "6",
        "correct_answer": "B"
    }, follow_redirects=True)


def teacher_logged_in(client):
    register(client, "Teacher", "teacher@test.com", "teacher", "test-teacher-code")
    login(client, "teacher@test.com")


def student_logged_in(client):
    register(client, "Student", "student@test.com", "student")
    login(client, "student@test.com")


def published_quiz(client):
    teacher_logged_in(client)
    create_quiz(client)
    quiz = models.fetch_one("SELECT * FROM quizzes WHERE title=?", ("Test Quiz",))
    add_question(client, quiz["id"])
    client.post(f"/quiz/{quiz['id']}/publish")
    client.get("/logout")
    return quiz


def test_teacher_can_create_quiz(client):
    teacher_logged_in(client)

    response = create_quiz(client)
    assert response.status_code == 200

    quiz = models.fetch_one("SELECT * FROM quizzes WHERE title=?", ("Test Quiz",))
    assert quiz is not None
    assert quiz["duration"] == 10
    assert quiz["published"] == 0


def test_quiz_duration_must_be_positive(client):
    teacher_logged_in(client)

    response = create_quiz(client, duration="0")

    assert b"positive duration" in response.data
    assert models.fetch_one(
        "SELECT * FROM quizzes WHERE title=?", ("Test Quiz",)
    ) is None


def test_cannot_publish_without_questions(client):
    teacher_logged_in(client)
    create_quiz(client)

    quiz = models.fetch_one("SELECT * FROM quizzes WHERE title=?", ("Test Quiz",))

    response = client.post(f"/quiz/{quiz['id']}/publish", follow_redirects=True)

    assert b"at least one question" in response.data
    assert models.fetch_one(
        "SELECT published FROM quizzes WHERE id=?", (quiz["id"],)
    )["published"] == 0


def test_published_quiz_cannot_be_edited(client):
    teacher_logged_in(client)
    create_quiz(client)

    quiz = models.fetch_one("SELECT * FROM quizzes WHERE title=?", ("Test Quiz",))
    add_question(client, quiz["id"])
    client.post(f"/quiz/{quiz['id']}/publish")

    response = client.get(f"/quiz/{quiz['id']}/questions", follow_redirects=True)

    assert b"cannot be modified" in response.data


def test_student_dashboard_lists_only_published_quizzes(client):
    teacher_logged_in(client)
    create_quiz(client)
    draft = models.fetch_one("SELECT * FROM quizzes WHERE title=?", ("Test Quiz",))

    client.post("/quiz/create", data={
        "title": "Second Quiz", "description": "", "duration": "5"
    }, follow_redirects=True)
    second = models.fetch_one("SELECT * FROM quizzes WHERE title=?", ("Second Quiz",))
    add_question(client, second["id"])
    client.post(f"/quiz/{second['id']}/publish")
    client.get("/logout")

    student_logged_in(client)
    body = client.get("/student").data

    assert b"Second Quiz" in body
    assert draft["title"].encode() not in body


def test_student_cannot_start_unpublished_quiz(client):
    teacher_logged_in(client)
    create_quiz(client)
    quiz = models.fetch_one("SELECT * FROM quizzes WHERE title=?", ("Test Quiz",))
    client.get("/logout")

    student_logged_in(client)
    response = client.post(f"/quiz/{quiz['id']}/start", follow_redirects=True)

    assert b"not available" in response.data
    assert models.fetch_one(
        "SELECT * FROM attempts WHERE quiz_id=?", (quiz["id"],)
    ) is None


def test_student_can_start_published_quiz(client):
    quiz = published_quiz(client)
    student_logged_in(client)

    response = client.post(f"/quiz/{quiz['id']}/start", follow_redirects=True)

    assert response.status_code == 200
    assert b"What is 2 + 2?" in response.data

    attempt = models.fetch_one("SELECT * FROM attempts WHERE quiz_id=?", (quiz["id"],))
    assert attempt is not None
    assert attempt["started_at"]
    assert attempt["status"] == "in_progress"


def test_student_gets_score_after_submitting(client):
    quiz = published_quiz(client)
    student_logged_in(client)
    client.post(f"/quiz/{quiz['id']}/start")

    attempt = models.fetch_one("SELECT * FROM attempts WHERE quiz_id=?", (quiz["id"],))
    question = models.fetch_one(
        "SELECT * FROM questions WHERE quiz_id=?", (quiz["id"],)
    )

    response = client.post(
        f"/attempt/{attempt['id']}",
        data={f"question_{question['id']}": "B"},
        follow_redirects=True
    )

    assert b"score is 1/1" in response.data

    attempt = models.fetch_one("SELECT * FROM attempts WHERE id=?", (attempt["id"],))
    assert attempt["score"] == 1
    assert attempt["status"] == "submitted"
