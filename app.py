
import threading

from flask import Flask, redirect, render_template, session, url_for

from controllers.auth_controller import auth_bp
from controllers.quiz_controller import quiz_bp
from controllers.result_controller import result_bp
from src.controllers.bank_controller import bank_bp
from core.database import DatabaseConnection
from repositories.attempt_repository import AttemptRepository


def start_expiry_worker(stop_event):
    def check_expired_attempts():
        while not stop_event.is_set():
            try:
                AttemptRepository().submit_expired()
            except Exception as error:
                print("Could not check expired attempts:", error)
            stop_event.wait(1)

    worker = threading.Thread(target=check_expired_attempts, daemon=True)
    worker.start()
    return worker


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "change-this-secret-key"
    if test_config:
        app.config.update(test_config)

    DatabaseConnection().create_tables()
    DatabaseConnection().add_sample_quiz()

    app.register_blueprint(auth_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(result_bp)
    app.register_blueprint(bank_bp)

    @app.route("/")
    def home():
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return render_template("dashboard.html")

    return app


app = create_app()


if __name__ == "__main__":
    stop_event = threading.Event()
    start_expiry_worker(stop_event)
    try:
        app.run(host="0.0.0.0", port=5000, debug=False)
    finally:
        stop_event.set()
