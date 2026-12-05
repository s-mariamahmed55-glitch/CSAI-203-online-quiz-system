from flask import Blueprint, render_template, request, redirect
from flask import url_for, flash, session, current_app
from werkzeug.security import generate_password_hash, check_password_hash

from models import get_connection

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if session.get("user_id"):
        if session.get("role") == "teacher":
            return redirect(url_for("teacher.dashboard"))
        return redirect(url_for("student.dashboard"))

    return render_template("index.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "student")
        teacher_code = request.form.get("teacher_code", "")

        if not name or not email or not password:
            flash("Please complete all required fields.", "error")
            return redirect(url_for("auth.register"))

        if role not in ("student", "teacher"):
            flash("Invalid account type.", "error")
            return redirect(url_for("auth.register"))

        if role == "teacher":
            expected_code = current_app.config.get(
                "TEACHER_REGISTRATION_CODE", "teacher-demo-203"
            )
            if teacher_code != expected_code:
                flash("Invalid teacher registration code.", "error")
                return redirect(url_for("auth.register"))

        db = get_connection()
        try:
            existing = db.execute(
                "SELECT id FROM users WHERE email = ?", (email,)
            ).fetchone()

            if existing:
                flash("This email is already registered.", "error")
                return redirect(url_for("auth.register"))

            password_hash = generate_password_hash(password)

            db.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (name, email, password_hash, role)
            )
            db.commit()

            flash("Account created successfully. Please log in.", "success")
            return redirect(url_for("auth.login"))

        finally:
            db.close()

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_connection()
        try:
            user = db.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()

            if user and check_password_hash(
                user["password_hash"], password
            ):
                session.clear()
                session["user_id"] = user["id"]
                session["name"] = user["name"]
                session["role"] = user["role"]

                if user["role"] == "teacher":
                    return redirect(url_for("teacher.dashboard"))

                return redirect(url_for("student.dashboard"))

            flash("Incorrect email or password.", "error")
        finally:
            db.close()

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
