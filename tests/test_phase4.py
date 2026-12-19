import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

import pytest
import models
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


def create_quiz(client):
    return client.post("/quiz/create", data={
        "title": "Test Quiz",
        "description": "Testing Phase 4",
        "duration": "10"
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


def test_teacher_can_create_quiz(client):
    register(client, "Teacher", "teacher@test.com",
             "teacher", "test-teacher-code")
    login(client, "teacher@test.com")

    response = create_quiz(client)
    assert response.status_code == 200


def test_quiz_duration_must_be_positive(client):
    register(client, "Teacher", "teacher@test.com",
             "teacher", "test-teacher-code")
    login(client, "teacher@test.com")

    response = client.post("/quiz/create", data={
        "title": "Invalid Quiz",
        "duration": "0"
    }, follow_redirects=True)

    assert b"Duration must be a positive" in response.data


def test_cannot_publish_without_questions(client):
    register(client, "Teacher", "teacher@test.com",
             "teacher", "test-teacher-code")
    login(client, "teacher@test.com")
    create_quiz(client)

    quiz = models.fetch_one(
        "SELECT * FROM quizzes WHERE title=?",
        ("Test Quiz",)
    )

    response = client.post(
        f"/quiz/{quiz['id']}/publish",
        follow_redirects=True
    )

    assert b"Add at least one question" in response.data


def test_student_cannot_start_unpublished_quiz(client):
    register(client, "Teacher", "teacher@test.com",
             "teacher", "test-teacher-code")
    login(client, "teacher@test.com")
    create_quiz(client)

    quiz = models.fetch_one(
        "SELECT * FROM quizzes WHERE title=?",
        ("Test Quiz",)
    )
    add_question(client, quiz["id"])

    client.get("/logout")
    register(client, "Student", "student@test.com", "student")
    login(client, "student@test.com")

    response = client.post(
        f"/quiz/{quiz['id']}/start"
    )

    assert response.status_code == 404


def test_student_can_start_published_quiz(client):
    register(client, "Teacher", "teacher@test.com",
             "teacher", "test-teacher-code")
    login(client, "teacher@test.com")
    create_quiz(client)

    quiz = models.fetch_one(
        "SELECT * FROM quizzes WHERE title=?",
        ("Test Quiz",)
    )

    add_question(client, quiz["id"])

    client.post(f"/quiz/{quiz['id']}/publish")
    client.get("/logout")

    register(client, "Student", "student@test.com", "student")
    login(client, "student@test.com")

    response = client.post(
        f"/quiz/{quiz['id']}/start",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"What is 2 + 2?" in response.data
