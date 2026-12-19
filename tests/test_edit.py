
import sqlite3
import pytest

from flask import Flask
import routes.edit as edit


@pytest.fixture
def setup_app(monkeypatch):

    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row

    db.executescript("""
        CREATE TABLE QUESTION_BANKS (
            id INTEGER PRIMARY KEY,
            owner_id INTEGER,
            title TEXT,
            description TEXT
        );

        CREATE TABLE QUIZZES (
            id INTEGER PRIMARY KEY,
            teacher_id INTEGER,
            title TEXT,
            duration INTEGER,
            published INTEGER
        );

        CREATE TABLE QUESTIONS (
            id INTEGER PRIMARY KEY,
            quiz_id INTEGER,
            question_text TEXT,
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct_answer TEXT
        );

        CREATE TABLE question_bank_questions (
            bank_id INTEGER,
            question_id INTEGER
        );
    """)

    db.execute("""
        INSERT INTO QUESTION_BANKS
        VALUES (1, 10, 'Old Bank', 'Old Description')
    """)

    db.execute("""
        INSERT INTO QUIZZES
        VALUES (1, 10, 'Old Quiz', 30, 0)
    """)

    db.execute("""
        INSERT INTO QUIZZES
        VALUES (2, 10, 'Published Quiz', 30, 1)
    """)

    db.execute("""
        INSERT INTO QUESTIONS
        VALUES (1, 2, 'Old Question', 'Option A', 'Option B', 'Option C', 'Option D', 'A')
    """)

    db.execute("""
        INSERT INTO question_bank_questions
        VALUES (1, 1)
    """)

    db.commit()

    monkeypatch.setattr(edit, "get_db", lambda: db)

    app = Flask(__name__)
    app.secret_key = "test-key"
    app.register_blueprint(edit.edit_bp)

    app.config["TESTING"] = True

    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 10
        session["role"] = "Instructor"

    yield client, db

    db.close()


def test_edit_question_bank(setup_app):

    client, db = setup_app

    response = client.post(
        "/instructor/question-banks/1/edit",
        data={
            "title": "Updated Bank",
            "description": "Updated Description"
        }
    )

    bank = db.execute("""
        SELECT * FROM QUESTION_BANKS
        WHERE id = 1
    """).fetchone()

    assert response.status_code == 302
    assert bank["title"] == "Updated Bank"


def test_edit_draft_quiz(setup_app):

    client, db = setup_app

    response = client.post(
        "/instructor/quizzes/1/edit",
        data={
            "title": "Updated Quiz",
            "duration_minutes": "45"
        }
    )

    quiz = db.execute("""
        SELECT * FROM QUIZZES
        WHERE id = 1
    """).fetchone()

    assert response.status_code == 302
    assert quiz["title"] == "Updated Quiz"
    assert quiz["duration"] == 45


def test_cannot_edit_published_quiz(setup_app):

    client, db = setup_app

    response = client.post(
        "/instructor/quizzes/2/edit",
        data={
            "title": "Changed Quiz",
            "duration_minutes": "60"
        }
    )

    assert response.status_code == 403


def test_cannot_edit_question_in_published_quiz(setup_app):

    client, db = setup_app

    response = client.post(
        "/instructor/questions/1/edit",
        data={
            "question_text": "Changed Question"
        }
    )

    assert response.status_code == 403


def test_cannot_edit_another_instructor_bank(setup_app):

    client, db = setup_app

    response = client.get(
        "/instructor/question-banks/999/edit"
    )

    assert response.status_code == 404
