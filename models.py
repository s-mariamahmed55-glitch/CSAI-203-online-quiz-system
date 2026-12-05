
import os
import sqlite3

from flask import current_app, g
from datetime import datetime, timezone


def get_db():
    if "db" not in g:
        os.makedirs(current_app.instance_path, exist_ok=True)

        db_path = os.path.join(
            current_app.instance_path,
            "quiz.db"
        )

        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):
    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    db = get_db()

    db.executescript("""
    CREATE TABLE IF NOT EXISTS USERS (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS QUIZZES (
        quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
        instructor_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        duration_minutes INTEGER NOT NULL CHECK(duration_minutes > 0),
        status TEXT NOT NULL DEFAULT 'Draft'
    );

    CREATE TABLE IF NOT EXISTS QUESTIONS (
        question_id INTEGER PRIMARY KEY AUTOINCREMENT,
        bank_id INTEGER,
        question_text TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS OPTIONS (
        option_id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_id INTEGER NOT NULL,
        option_label TEXT NOT NULL,
        option_text TEXT NOT NULL,
        is_correct INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY(question_id)
            REFERENCES QUESTIONS(question_id)
    );

    CREATE TABLE IF NOT EXISTS QUIZ_QUESTIONS (
        quiz_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        question_order INTEGER NOT NULL,
        PRIMARY KEY(quiz_id, question_id),
        FOREIGN KEY(quiz_id) REFERENCES QUIZZES(quiz_id),
        FOREIGN KEY(question_id) REFERENCES QUESTIONS(question_id)
    );

    CREATE TABLE IF NOT EXISTS QUIZ_ATTEMPTS (
        attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        started_at TEXT NOT NULL,
        submitted_at TEXT,
        status TEXT NOT NULL DEFAULT 'In Progress',
        score INTEGER DEFAULT 0,
        correct_count INTEGER DEFAULT 0,
        incorrect_count INTEGER DEFAULT 0,
        FOREIGN KEY(quiz_id) REFERENCES QUIZZES(quiz_id),
        FOREIGN KEY(student_id) REFERENCES USERS(user_id)
    );

    CREATE TABLE IF NOT EXISTS STUDENT_ANSWERS (
        answer_id INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        selected_option_id INTEGER,
        answered_at TEXT,
        UNIQUE(attempt_id, question_id),
        FOREIGN KEY(attempt_id) REFERENCES QUIZ_ATTEMPTS(attempt_id),
        FOREIGN KEY(question_id) REFERENCES QUESTIONS(question_id),
        FOREIGN KEY(selected_option_id) REFERENCES OPTIONS(option_id)
    );
    """)

    db.commit()


def get_utc_now():
    return datetime.now(timezone.utc).isoformat()
