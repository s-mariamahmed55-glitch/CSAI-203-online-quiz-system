from flask import Flask, redirect, render_template, session, url_for

from controllers.auth_controller import auth_bp
from controllers.quiz_controller import quiz_bp
from controllers.result_controller import result_bp
from core.database import DatabaseConnection


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "change-this-secret-key"

    DatabaseConnection().create_tables()
    DatabaseConnection().add_sample_quiz()

    app.register_blueprint(auth_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(result_bp)

    @app.route("/")
    def home():
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return render_template("dashboard.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
