
import sqlite3
import pytest

from flask import Flask
import routes.edit as edit


@pytest.fixture
def setup_app(monkeypatch):

    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row

    db.executescript("""
        CREATE TABLE USERS (
            user_id INTEGER PRIMARY KEY,
            role TEXT
        );

        CREATE TABLE QUESTION_BANKS (
            bank_id INTEGER PRIMARY KEY,
            instructor_id INTEGER,
            title TEXT,
            description TEXT
        );

        CREATE TABLE QUIZZES (
            quiz_id INTEGER PRIMARY KEY,
            instructor_id INTEGER,
            title TEXT,
            duration_minutes INTEGER,
            status TEXT
        );

        CREATE TABLE QUESTIONS (
            question_id INTEGER PRIMARY KEY,
            bank_id INTEGER,
            question_text TEXT
        );

        CREATE TABLE OPTIONS (
            option_id INTEGER PRIMARY KEY,
            question_id INTEGER,
            option_label TEXT,
            option_text TEXT,
            is_correct INTEGER
        );

        CREATE TABLE QUIZ_QUESTIONS (
            quiz_id INTEGER,
            question_id INTEGER
        );
    """)

    db.execute("""
        INSERT INTO QUESTION_BANKS
        VALUES (1, 10, 'Old Bank', 'Old Description')
    """)

    db.execute("""
        INSERT INTO QUIZZES
        VALUES (1, 10, 'Old Quiz', 30, 'Draft')
    """)

    db.execute("""
        INSERT INTO QUIZZES
        VALUES (2, 10, 'Published Quiz', 30, 'Published')
    """)

    db.execute("""
        INSERT INTO QUESTIONS
        VALUES (1, 1, 'Old Question')
    """)

    for label in ["A", "B", "C", "D"]:
        db.execute("""
            INSERT INTO OPTIONS
            (question_id, option_label, option_text, is_correct)
            VALUES (1, ?, ?, ?)
        """, (
            label,
            "Option " + label,
            int(label == "A")
        ))

    db.execute("""
        INSERT INTO QUIZ_QUESTIONS
        VALUES (2, 1)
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
        WHERE bank_id = 1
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
        WHERE quiz_id = 1
    """).fetchone()

    assert response.status_code == 302
    assert quiz["title"] == "Updated Quiz"
    assert quiz["duration_minutes"] == 45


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
