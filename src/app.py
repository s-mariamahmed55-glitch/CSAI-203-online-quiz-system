import os
from flask import Flask
from models import initialize_database
from controllers.controller import controller


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY",
            "development-key-change-before-deployment"
        ),
        TEACHER_REGISTRATION_CODE=os.environ.get(
            "TEACHER_REGISTRATION_CODE",
            "teacher-demo-203"
        )
    )

    if test_config:
        app.config.update(test_config)

    initialize_database()
    app.register_blueprint(controller)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
