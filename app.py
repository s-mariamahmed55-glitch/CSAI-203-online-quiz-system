
from flask import Flask, render_template, redirect, url_for, session

from models import init_db, close_db
from routes.quiz import quiz_bp
from routes.results import results_bp


app = Flask(__name__)

app.config["SECRET_KEY"] = "change-this-to-a-random-secret-key"

app.register_blueprint(quiz_bp)
app.register_blueprint(results_bp)


with app.app_context():
    init_db()

app.teardown_appcontext(close_db)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login")
def login():
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
