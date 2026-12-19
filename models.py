import os
import sqlite3
from pathlib import Path
from flask import g

DATABASE = Path(
    os.environ.get("DATABASE_PATH", str(Path(__file__).with_name("quiz_system.db")))
)


def get_connection():
    parent = Path(DATABASE).parent
    if str(parent) and not parent.exists():
        parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_db():
    if "db" not in g:
        g.db = get_connection()
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def initialize_database():
    with get_connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('teacher', 'student'))
        );

        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            duration INTEGER NOT NULL CHECK(duration > 0),
            published INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(teacher_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_answer TEXT NOT NULL
                CHECK(correct_answer IN ('A','B','C','D')),
            FOREIGN KEY(quiz_id) REFERENCES quizzes(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS question_banks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            owner_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS question_bank_questions (
            bank_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            PRIMARY KEY (bank_id, question_id),
            FOREIGN KEY(bank_id) REFERENCES question_banks(id)
                ON DELETE CASCADE,
            FOREIGN KEY(question_id) REFERENCES questions(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            quiz_id INTEGER NOT NULL,
            started_at TEXT NOT NULL,
            submitted_at TEXT,
            score INTEGER DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'in_progress'
                CHECK(status IN ('in_progress','submitted','expired')),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(quiz_id) REFERENCES quizzes(id)
        );

        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            selected_option TEXT,
            FOREIGN KEY(attempt_id) REFERENCES attempts(id)
                ON DELETE CASCADE,
            FOREIGN KEY(question_id) REFERENCES questions(id)
        );
        """)
        columns = [row[1] for row in db.execute("PRAGMA table_info(attempts)")]
        if "feedback" not in columns:
            db.execute("ALTER TABLE attempts ADD COLUMN feedback TEXT")
        columns = [row[1] for row in db.execute("PRAGMA table_info(question_banks)")]
        if "available" not in columns:
            db.execute("ALTER TABLE question_banks ADD COLUMN available INTEGER NOT NULL DEFAULT 0")
        if "duration" not in columns:
            db.execute("ALTER TABLE question_banks ADD COLUMN duration INTEGER NOT NULL DEFAULT 15")
        columns = [row[1] for row in db.execute("PRAGMA table_info(quizzes)")]
        if "bank_id" not in columns:
            db.execute("ALTER TABLE quizzes ADD COLUMN bank_id INTEGER")
        if "assessment_student_id" not in columns:
            db.execute("ALTER TABLE quizzes ADD COLUMN assessment_student_id INTEGER")


def fetch_one(query, values=()):
    with get_connection() as db:
        return db.execute(query, values).fetchone()


def fetch_all(query, values=()):
    with get_connection() as db:
        return db.execute(query, values).fetchall()


def execute(query, values=()):
    with get_connection() as db:
        cursor = db.execute(query, values)
        return cursor.lastrowid
