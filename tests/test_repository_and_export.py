"""Repository pattern and FR23 export coverage on the current application schema."""

import csv
import io

import pytest

import models
from repositories import AttemptRepository, QuizRepository, RepositoryFactory, UserRepository


def login_as_teacher(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "teacher"


def create_attempts():
    db = models.get_connection()
    try:
        student = db.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES ('Sara', 'sara@example.com', 'unused', 'student')
            """
        ).lastrowid
        db.execute(
            """
            INSERT INTO attempts (user_id, quiz_id, started_at, submitted_at, score, status)
            VALUES (?, 1, '2026-01-01T10:00:00', '2026-01-01T10:15:00', 2, 'submitted')
            """,
            (student,),
        )
        db.execute(
            """
            INSERT INTO attempts (user_id, quiz_id, started_at, score, status)
            VALUES (?, 1, '2026-01-01T10:00:00', 99, 'in_progress')
            """,
            (student,),
        )
        db.commit()
    finally:
        db.close()


def test_repository_factory_creates_supported_repositories():
    assert isinstance(RepositoryFactory.get_repository("user"), UserRepository)
    assert isinstance(RepositoryFactory.get_repository("quiz"), QuizRepository)
    assert isinstance(RepositoryFactory.get_repository("attempt"), AttemptRepository)
    with pytest.raises(ValueError):
        RepositoryFactory.get_repository("missing")


def test_user_repository_creates_and_reads_user(client):
    users = UserRepository()
    user_id = users.create("Repository User", "repository@example.com", "hash", "student")
    user = users.get_by_email("repository@example.com")
    assert user["id"] == user_id
    assert user["name"] == "Repository User"


def test_quiz_repository_reads_owned_quiz(client):
    quizzes = QuizRepository()
    assert quizzes.get_by_id(1)["title"] == "Python Basics Quiz"
    assert quizzes.get_owned_by(1, 1)["teacher_id"] == 1
    assert quizzes.get_owned_by(1, 999) is None


def test_attempt_repository_excludes_active_attempts(client):
    create_attempts()
    grades = AttemptRepository().get_grades_for_quiz(1)
    assert [(grade["name"], grade["score"]) for grade in grades] == [("Sara", 2)]
    distribution = AttemptRepository().get_score_distribution(1)
    assert [(row["score"], row["total"]) for row in distribution] == [(2, 1)]


def test_export_requires_authenticated_teacher(client):
    assert client.get("/quizzes/1/export-grades").status_code == 302
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = "student"
    assert client.get("/quizzes/1/export-grades").status_code == 302


def test_export_csv_has_submitted_names_and_scores_only(client):
    create_attempts()
    login_as_teacher(client)
    response = client.get("/quiz/1/report/export")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment; filename=quiz_1_grades.csv" in response.headers["Content-Disposition"]
    rows = list(csv.reader(io.StringIO(response.get_data(as_text=True))))
    assert rows == [["Student Name", "Submitted Score", "Submitted At"], ["Sara", "2", "2026-01-01T10:15:00"]]


def test_export_empty_report_and_missing_or_foreign_quiz(client):
    login_as_teacher(client)
    response = client.get("/quizzes/1/export-grades")
    assert list(csv.reader(io.StringIO(response.get_data(as_text=True)))) == [
        ["Student Name", "Submitted Score", "Submitted At"]
    ]
    assert client.get("/quiz/999/report/export").status_code == 404

    db = models.get_connection()
    try:
        other_teacher = db.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES ('Other Teacher', 'other@example.com', 'unused', 'teacher')
            """
        ).lastrowid
        other_quiz = db.execute(
            "INSERT INTO quizzes (teacher_id, title, duration) VALUES (?, 'Other', 10)",
            (other_teacher,),
        ).lastrowid
        db.commit()
    finally:
        db.close()
    assert client.get(f"/quiz/{other_quiz}/report/export").status_code == 404
