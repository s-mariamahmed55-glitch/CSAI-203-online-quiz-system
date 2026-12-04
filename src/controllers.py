from flask import Blueprint, request, jsonify, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from .models import get_connection

quiz_controller = Blueprint("quiz_controller", __name__)


@quiz_controller.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or request.form

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO users (name, email, password, role)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, generate_password_hash(password), "student")
        )
        connection.commit()
        return jsonify({"message": "Account created successfully"}), 201

    except Exception:
        return jsonify({"error": "Email already exists"}), 409

    finally:
        connection.close()


@quiz_controller.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or request.form

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    connection = get_connection()
    user = connection.execute(
        "SELECT * FROM users WHERE email = ?", (email,)
    ).fetchone()
    connection.close()

    if user and check_password_hash(user["password"], password):
        return jsonify({
            "message": "Login successful",
            "user_id": user["id"],
            "name": user["name"],
            "role": user["role"]
        }), 200

    return jsonify({"error": "Invalid email or password"}), 401


@quiz_controller.route("/api/quizzes", methods=["GET"])
def get_quizzes():
    connection = get_connection()

    quizzes = connection.execute(
        "SELECT id, title, duration FROM quizzes WHERE published = 1"
    ).fetchall()

    connection.close()

    return jsonify([dict(quiz) for quiz in quizzes])


@quiz_controller.route("/quizzes/<int:quiz_id>/questions", methods=["GET"])
def get_questions(quiz_id):
    connection = get_connection()

    questions = connection.execute(
        """
        SELECT id, question_text, option_a, option_b, option_c, option_d
        FROM questions
        WHERE quiz_id = ?
        """,
        (quiz_id,)
    ).fetchall()

    connection.close()

    return jsonify([dict(question) for question in questions])


@quiz_controller.route("/quizzes/<int:quiz_id>/submit", methods=["POST"])
def submit_quiz(quiz_id):
    data = request.get_json(silent=True) or {}

    if not data.get("user_id"):
        return jsonify({"error": "User ID is required"}), 400

    answers = data.get("answers", {})
    connection = get_connection()

    questions = connection.execute(
        "SELECT id, correct_answer FROM questions WHERE quiz_id = ?",
        (quiz_id,)
    ).fetchall()

    score = 0

    for question in questions:
        selected = answers.get(str(question["id"]))
        if selected == question["correct_answer"]:
            score += 1

    connection.execute(
        """
        INSERT INTO attempts (user_id, quiz_id, score)
        VALUES (?, ?, ?)
        """,
        (data["user_id"], quiz_id, score)
    )

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Quiz submitted successfully",
        "score": score,
        "total_questions": len(questions)
    })
@quiz_controller.route("/teacher/quizzes", methods=["POST"])
def create_quiz():
    data = request.get_json(silent=True) or request.form

    title = data.get("title")
    duration = data.get("duration")

    if not title or not duration:
        return jsonify({"error": "Title and duration are required"}), 400

    try:
        duration = int(duration)
        if duration <= 0:
            return jsonify({"error": "Duration must be positive"}), 400
    except ValueError:
        return jsonify({"error": "Duration must be a number"}), 400

    connection = get_connection()
    connection.execute(
        "INSERT INTO quizzes (title, duration) VALUES (?, ?)",
        (title, duration)
    )
    connection.commit()
    connection.close()

    return redirect(url_for("teacher_dashboard"))


@quiz_controller.route("/teacher/quizzes/<int:quiz_id>/publish", methods=["POST"])
def publish_quiz(quiz_id):
    connection = get_connection()

    connection.execute(
        "UPDATE quizzes SET published = 1 WHERE id = ?",
        (quiz_id,)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("teacher_dashboard"))

