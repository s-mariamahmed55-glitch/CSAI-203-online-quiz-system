"""Create a demo teacher, a question bank and a published quiz.

Run it once from the project folder:

    python seed.py

It does nothing if the database already has users.
"""
from werkzeug.security import generate_password_hash

import models


TEACHER_EMAIL = "teacher@example.com"
TEACHER_PASSWORD = "pass1234"


def seed():
    models.initialize_database()

    db = models.get_connection()
    try:
        existing = db.execute("SELECT COUNT(*) AS total FROM users").fetchone()
        if existing["total"] > 0:
            print("Database already has users, nothing to seed.")
            return

        db.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (?, ?, ?, 'teacher')
            """,
            ("Demo Teacher", TEACHER_EMAIL, generate_password_hash(TEACHER_PASSWORD))
        )
        teacher_id = db.execute(
            "SELECT id FROM users WHERE email = ?", (TEACHER_EMAIL,)
        ).fetchone()["id"]

        db.execute(
            """
            INSERT INTO question_banks (title, description, owner_id)
            VALUES (?, ?, ?)
            """,
            ("Python Basics Bank", "Reusable Python questions", teacher_id)
        )
        bank_id = db.execute(
            "SELECT id FROM question_banks WHERE owner_id = ?", (teacher_id,)
        ).fetchone()["id"]

        bank_questions = [
            ("Which keyword creates a function in Python?",
             "func", "def", "function", "make", "B"),
            ("Which data type stores True or False?",
             "string", "integer", "boolean", "list", "C")
        ]

        for question in bank_questions:
            cursor = db.execute(
                """
                INSERT INTO questions
                (quiz_id, question_text, option_a, option_b,
                 option_c, option_d, correct_answer)
                VALUES (NULL, ?, ?, ?, ?, ?, ?)
                """,
                question
            )
            db.execute(
                """
                INSERT INTO question_bank_questions (bank_id, question_id)
                VALUES (?, ?)
                """,
                (bank_id, cursor.lastrowid)
            )

        db.execute(
            """
            INSERT INTO quizzes
            (teacher_id, title, description, duration, published)
            VALUES (?, ?, ?, ?, 1)
            """,
            (teacher_id, "Python Basics Quiz", "Sample published quiz", 10)
        )
        quiz_id = db.execute(
            "SELECT id FROM quizzes WHERE teacher_id = ?", (teacher_id,)
        ).fetchone()["id"]

        quiz_questions = [
            ("What is 2 + 2?", "3", "4", "5", "6", "B"),
            ("Which of these is a Python list?", "[1, 2, 3]", "{1: 2}", "(1, 2)", "<1, 2>", "A")
        ]

        for question in quiz_questions:
            db.execute(
                """
                INSERT INTO questions
                (quiz_id, question_text, option_a, option_b,
                 option_c, option_d, correct_answer)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (quiz_id,) + question
            )

        db.commit()

        print("Seeded:")
        print("  teacher:", TEACHER_EMAIL, "/", TEACHER_PASSWORD)
        print("  bank: Python Basics Bank (2 questions)")
        print("  quiz: Python Basics Quiz (published, 10 minutes, 2 questions)")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
