import os
import sqlite3


class DatabaseConnection:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseConnection, cls).__new__(cls)
        return cls._instance

    def get_connection(self):
        folder = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        database_path = os.environ.get("QUIZ_DATABASE_PATH", os.path.join(folder, "quiz_system.db"))
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def create_tables(self):
        connection = self.get_connection()
        cursor = connection.cursor()
        cursor.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'instructor'))
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS question_banks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instructor_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            available INTEGER NOT NULL DEFAULT 0,
            duration INTEGER NOT NULL DEFAULT 15,
            FOREIGN KEY (instructor_id) REFERENCES users(id)
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS bank_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bank_id INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            FOREIGN KEY (bank_id) REFERENCES question_banks(id)
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL,
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            quiz_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            correct_answers INTEGER NOT NULL,
            question_count INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        )""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            selected_option TEXT,
            FOREIGN KEY (attempt_id) REFERENCES attempts(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )""")
        columns = [row[1] for row in cursor.execute("PRAGMA table_info(quizzes)").fetchall()]
        if "duration" not in columns:
            cursor.execute("ALTER TABLE quizzes ADD COLUMN duration INTEGER NOT NULL DEFAULT 15")
        if "bank_id" not in columns:
            cursor.execute("ALTER TABLE quizzes ADD COLUMN bank_id INTEGER")
        if "assessment_student_id" not in columns:
            cursor.execute("ALTER TABLE quizzes ADD COLUMN assessment_student_id INTEGER")
        bank_columns = [row[1] for row in cursor.execute("PRAGMA table_info(question_banks)").fetchall()]
        if "available" not in bank_columns:
            cursor.execute("ALTER TABLE question_banks ADD COLUMN available INTEGER NOT NULL DEFAULT 0")
        if "duration" not in bank_columns:
            cursor.execute("ALTER TABLE question_banks ADD COLUMN duration INTEGER NOT NULL DEFAULT 15")
        columns = [row[1] for row in cursor.execute("PRAGMA table_info(attempts)").fetchall()]
        if "started_at" not in columns:
            cursor.execute("ALTER TABLE attempts ADD COLUMN started_at REAL")
        if "deadline" not in columns:
            cursor.execute("ALTER TABLE attempts ADD COLUMN deadline REAL")
        if "status" not in columns:
            cursor.execute("ALTER TABLE attempts ADD COLUMN status TEXT NOT NULL DEFAULT 'submitted'")
        connection.commit()
        connection.close()

    def add_sample_quiz(self):
        connection = self.get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM quizzes WHERE title = ?", ("Python Basics Quiz",))
        if cursor.fetchone() is None:
            try:
                duration = max(1, int(os.environ.get("QUIZ_SAMPLE_DURATION", "15")))
            except ValueError:
                duration = 15
            cursor.execute("INSERT INTO quizzes (title, duration) VALUES (?, ?)", ("Python Basics Quiz", duration))
            quiz_id = cursor.lastrowid
            questions = [
                (quiz_id, "Which keyword creates a function in Python?", "func", "def", "function", "make", "B"),
                (quiz_id, "What is 2 + 3?", "4", "5", "6", "7", "B"),
                (quiz_id, "Which data type stores True or False?", "string", "integer", "boolean", "list", "C"),
            ]
            cursor.executemany("""INSERT INTO questions
                (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option)
                VALUES (?, ?, ?, ?, ?, ?, ?)""", questions)
            connection.commit()
        connection.close()
