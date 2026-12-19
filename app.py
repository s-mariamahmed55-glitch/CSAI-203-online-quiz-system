import os

from flask import Flask

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from models import initialize_database, close_db
from controllers import register_controllers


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
    register_controllers(app)
    app.teardown_appcontext(close_db)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "1") == "1"
    )
