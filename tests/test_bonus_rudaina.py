from datetime import datetime

import models

from patterns.singleton import GradingService
from patterns.strategy import (
    MultipleChoiceStrategy,
    PercentageStrategy
)


def test_singleton():
    first = GradingService()
    second = GradingService()

    assert first is second


def test_multiple_choice_strategy():
    answers = [
        {"selected_option": "A", "correct_answer": "A"},
        {"selected_option": "B", "correct_answer": "C"},
        {"selected_option": None, "correct_answer": "D"}
    ]

    assert MultipleChoiceStrategy().calculate(answers) == 1


def test_percentage_strategy():
    answers = [
        {"selected_option": "A", "correct_answer": "A"},
        {"selected_option": "B", "correct_answer": "C"}
    ]

    assert PercentageStrategy().calculate(answers) == 50


def test_empty_percentage():
    assert PercentageStrategy().calculate([]) == 0


def test_grading_service_strategy():
    answers = [
        {"selected_option": "B", "correct_answer": "B"}
    ]

    service = GradingService()

    assert service.grade(answers, MultipleChoiceStrategy()) == 1
    assert service.grade(answers, PercentageStrategy()) == 100


def test_set_attempt_limit(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "teacher"

    response = client.post(
        "/quiz/1/attempt-limit",
        data={"attempt_limit": "2"}
    )

    assert response.status_code == 302

    quiz = models.fetch_one(
        "SELECT attempt_limit FROM quizzes WHERE id = 1"
    )

    assert quiz["attempt_limit"] == 2


def test_invalid_attempt_limit(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "teacher"

    client.post(
        "/quiz/1/attempt-limit",
        data={"attempt_limit": "-2"}
    )

    quiz = models.fetch_one(
        "SELECT attempt_limit FROM quizzes WHERE id = 1"
    )

    assert quiz["attempt_limit"] is None


def test_unlimited_attempt_setting(client):
    models.execute(
        "UPDATE quizzes SET attempt_limit = 2 WHERE id = 1"
    )

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "teacher"

    client.post(
        "/quiz/1/attempt-limit",
        data={"attempt_limit": ""}
    )

    quiz = models.fetch_one(
        "SELECT attempt_limit FROM quizzes WHERE id = 1"
    )

    assert quiz["attempt_limit"] is None


def test_attempt_limit_enforced(student):
    models.execute(
        "UPDATE quizzes SET attempt_limit = 1 WHERE id = 1"
    )

    student.post("/quiz/1/start")

    attempt = models.fetch_one(
        "SELECT * FROM attempts WHERE quiz_id = 1"
    )

    student.post(f"/attempt/{attempt['id']}")

    response = student.post(
        "/quiz/1/start",
        follow_redirects=True
    )

    assert b"reached the attempt limit" in response.data

    count = models.fetch_one(
        "SELECT COUNT(*) AS total FROM attempts WHERE quiz_id = 1"
    )

    assert count["total"] == 1


def test_resume_active_attempt(student):
    models.execute(
        "UPDATE quizzes SET attempt_limit = 1 WHERE id = 1"
    )

    first = student.post("/quiz/1/start")
    second = student.post("/quiz/1/start")

    assert first.location == second.location

    count = models.fetch_one(
        "SELECT COUNT(*) AS total FROM attempts WHERE quiz_id = 1"
    )

    assert count["total"] == 1


def test_unlimited_attempts(student):
    student.post("/quiz/1/start")

    attempt = models.fetch_one(
        "SELECT * FROM attempts WHERE quiz_id = 1"
    )

    student.post(f"/attempt/{attempt['id']}")
    student.post("/quiz/1/start")

    count = models.fetch_one(
        "SELECT COUNT(*) AS total FROM attempts WHERE quiz_id = 1"
    )

    assert count["total"] == 2


def test_student_cannot_set_limit(student):
    student.post(
        "/quiz/1/attempt-limit",
        data={"attempt_limit": "5"}
    )

    quiz = models.fetch_one(
        "SELECT attempt_limit FROM quizzes WHERE id = 1"
    )

    assert quiz["attempt_limit"] is None


def test_save_quiz(student):
    response = student.post("/quiz/1/save")

    assert response.status_code == 302

    saved = models.fetch_one(
        "SELECT * FROM saved_quizzes WHERE quiz_id = 1"
    )

    assert saved is not None


def test_duplicate_saved_quiz(student):
    student.post("/quiz/1/save")
    student.post("/quiz/1/save")

    count = models.fetch_one(
        "SELECT COUNT(*) AS total FROM saved_quizzes"
    )

    assert count["total"] == 1


def test_view_saved_quizzes(student):
    student.post("/quiz/1/save")

    response = student.get("/saved-quizzes")

    assert response.status_code == 200
    assert b"Python Basics Quiz" in response.data


def test_remove_saved_quiz(student):
    student.post("/quiz/1/save")
    student.post("/quiz/1/unsave")

    saved = models.fetch_one(
        "SELECT * FROM saved_quizzes WHERE quiz_id = 1"
    )

    assert saved is None


def test_cannot_save_unpublished_quiz(student):
    models.execute(
        "UPDATE quizzes SET published = 0 WHERE id = 1"
    )

    response = student.post("/quiz/1/save")

    assert response.status_code == 404


def test_saved_quizzes_are_private(student):
    student.post("/quiz/1/save")

    student.get("/logout")

    student.post("/register", data={
        "name": "Second Student",
        "email": "second@example.com",
        "password": "password",
        "role": "student"
    })

    student.post("/login", data={
        "email": "second@example.com",
        "password": "password"
    })

    response = student.get("/saved-quizzes")

    assert b"Python Basics Quiz" not in response.data

    student.post("/quiz/1/unsave")

    saved = models.fetch_one(
        "SELECT * FROM saved_quizzes WHERE quiz_id = 1"
    )

    assert saved is not None


def test_teacher_cannot_save_quiz(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "teacher"

    client.post("/quiz/1/save")

    assert models.fetch_one(
        "SELECT * FROM saved_quizzes"
    ) is None


def test_unauthenticated_saved_quizzes(client):
    response = client.get("/saved-quizzes")

    assert response.status_code == 302