from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from repositories.repository_factory import RepositoryFactory

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")
        user_repo = RepositoryFactory.get_repository("user")

        if not name or not email or not password or role not in ("student", "instructor"):
            flash("Please complete every field and choose a valid role.")
        elif user_repo.get_by_email(email):
            flash("This email is already registered.")
        else:
            user_repo.create(name, email, generate_password_hash(password), role)
            flash("Registration successful. Please log in.")
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = RepositoryFactory.get_repository("user").get_by_email(email)
        if user and check_password_hash(user.password_hash, password):
            session.clear()
            session["user_id"] = user.id
            session["name"] = user.name
            session["role"] = user.role
            return redirect(url_for("home"))
        flash("Invalid email or password.")
    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("auth.login"))
