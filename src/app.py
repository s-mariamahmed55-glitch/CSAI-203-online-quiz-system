from flask import Flask, render_template
from .controllers import quiz_controller
from .models import initialize_database, get_connection

app = Flask(__name__, template_folder="templates")

app.register_blueprint(quiz_controller)

initialize_database()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login")
def login():
    return render_template("login.html")


@app.route("/register")
def register():
    return render_template("register.html")


@app.route("/quizzes")
def quizzes():
    connection = get_connection()

    quizzes = connection.execute(
        "SELECT id, title, duration FROM quizzes WHERE published = 1"
    ).fetchall()

    connection.close()

    return render_template("quizzes.html", quizzes=quizzes)


@app.route("/teacher")
def teacher_dashboard():
    connection = get_connection()

    quizzes = connection.execute(
        "SELECT id, title, duration, published FROM quizzes"
    ).fetchall()

    connection.close()

    return render_template("teacher_dashboard.html", quizzes=quizzes)


if __name__ == "__main__":
    app.run(debug=True)
