from flask import Blueprint, abort, flash, redirect, session
from core.database import DatabaseConnection

fr12_bp = Blueprint("fr12", __name__)


def get_db():
    connection = DatabaseConnection().get_connection()
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def prepare_database(connection):
    # Add quiz ownership to the existing database
    columns = [
        row["name"]
        for row in connection.execute("PRAGMA table_info(quizzes)").fetchall()
    ]

    if "owner_id" not in columns:
        connection.execute(
            "ALTER TABLE quizzes ADD COLUMN owner_id INTEGER"
        )

    # Question banks
    connection.execute("""
        CREATE TABLE IF NOT EXISTS question_banks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            FOREIGN KEY (owner_id) REFERENCES users(id)
        )
    """)

    # Connect questions to question banks
    connection.execute("""
        CREATE TABLE IF NOT EXISTS question_bank_questions (
            bank_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            PRIMARY KEY (bank_id, question_id),
            FOREIGN KEY (bank_id) REFERENCES question_banks(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        )
    """)

    connection.commit()


def current_instructor():
    user_id = session.get("user_id")

    if user_id is None:
        abort(401)

    return user_id


def question_has_other_owner(connection, question_id, user_id):
    row = connection.execute("""
        SELECT 1
        FROM question_bank_questions qbq
        JOIN question_banks qb ON qb.id = qbq.bank_id
        WHERE qbq.question_id = ?
        AND qb.owner_id != ?
        LIMIT 1
    """, (question_id, user_id)).fetchone()

    return row is not None


@fr12_bp.route("/banks/<int:bank_id>/delete", methods=["POST"])
def delete_bank(bank_id):
    user_id = current_instructor()
    connection = get_db()

    try:
        prepare_database(connection)

        bank = connection.execute("""
            SELECT id FROM question_banks
            WHERE id = ? AND owner_id = ?
        """, (bank_id, user_id)).fetchone()

        if bank is None:
            abort(404)

        connection.execute("""
            DELETE FROM question_bank_questions
            WHERE bank_id = ?
        """, (bank_id,))

        connection.execute("""
            DELETE FROM question_banks
            WHERE id = ? AND owner_id = ?
        """, (bank_id, user_id))

        connection.commit()
        flash("Question bank deleted successfully.", "success")

    finally:
        connection.close()

    return redirect("/")


@fr12_bp.route("/questions/<int:question_id>/delete", methods=["POST"])
def delete_question(question_id):
    user_id = current_instructor()
    connection = get_db()

    try:
        prepare_database(connection)

        question = connection.execute("""
            SELECT q.id, q.quiz_id
            FROM questions q
            WHERE q.id = ?
        """, (question_id,)).fetchone()

        if question is None:
            abort(404)

        quiz_owner = connection.execute("""
            SELECT owner_id FROM quizzes
            WHERE id = ?
        """, (question["quiz_id"],)).fetchone()

        bank_owner = connection.execute("""
            SELECT 1
            FROM question_bank_questions qbq
            JOIN question_banks qb ON qb.id = qbq.bank_id
            WHERE qbq.question_id = ? AND qb.owner_id = ?
            LIMIT 1
        """, (question_id, user_id)).fetchone()

        owns_quiz = (
            quiz_owner is not None
            and quiz_owner["owner_id"] == user_id
        )

        if not owns_quiz and bank_owner is None:
            abort(404)

        if question_has_other_owner(connection, question_id, user_id):
            abort(409, description="This question is linked to another user's bank.")

        answer = connection.execute("""
            SELECT 1 FROM answers
            WHERE question_id = ?
            LIMIT 1
        """, (question_id,)).fetchone()

        if answer is not None:
            abort(409, description="This question has existing answers.")

        connection.execute("""
            DELETE FROM question_bank_questions
            WHERE question_id = ?
        """, (question_id,))

        connection.execute("""
            DELETE FROM questions WHERE id = ?
        """, (question_id,))

        connection.commit()
        flash("Question deleted successfully.", "success")

    finally:
        connection.close()

    return redirect("/")


@fr12_bp.route("/quizzes/<int:quiz_id>/delete", methods=["POST"])
def delete_quiz(quiz_id):
    user_id = current_instructor()
    connection = get_db()

    try:
        prepare_database(connection)

        quiz = connection.execute("""
            SELECT id FROM quizzes
            WHERE id = ? AND owner_id = ?
        """, (quiz_id, user_id)).fetchone()

        if quiz is None:
            abort(404)

        linked_questions = connection.execute("""
            SELECT id FROM questions WHERE quiz_id = ?
        """, (quiz_id,)).fetchall()

        for question in linked_questions:
            if question_has_other_owner(connection, question["id"], user_id):
                abort(
                    409,
                    description="A question is linked to another user's bank."
                )

        connection.execute("""
            DELETE FROM answers
            WHERE attempt_id IN (
                SELECT id FROM attempts WHERE quiz_id = ?
            )
        """, (quiz_id,))

        connection.execute("""
            DELETE FROM attempts WHERE quiz_id = ?
        """, (quiz_id,))

        connection.execute("""
            DELETE FROM question_bank_questions
            WHERE question_id IN (
                SELECT id FROM questions WHERE quiz_id = ?
            )
        """, (quiz_id,))

        connection.execute("""
            DELETE FROM questions WHERE quiz_id = ?
        """, (quiz_id,))

        connection.execute("""
            DELETE FROM quizzes
            WHERE id = ? AND owner_id = ?
        """, (quiz_id, user_id))

        connection.commit()
        flash("Quiz deleted successfully.", "success")

    finally:
        connection.close()

    return redirect("/")
