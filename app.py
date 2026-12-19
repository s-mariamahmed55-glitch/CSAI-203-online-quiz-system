import os
import tempfile

from flask import Flask

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import models
from models import initialize_database
from controllers import register_controllers


PROJECT_FOLDER = os.path.dirname(os.path.abspath(__file__))


class BaseConfig:
    """Settings shared by every configuration."""

    SECRET_KEY = os.environ.get(
        "SECRET_KEY", "development-key-change-before-deployment"
    )
    TEACHER_REGISTRATION_CODE = os.environ.get(
        "TEACHER_REGISTRATION_CODE", "teacher-demo-203"
    )
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(PROJECT_FOLDER, "quiz_system.db")
    )


class DevelopmentConfig(BaseConfig):
    """Local work: debug on, database file in the project folder."""

    DEBUG = True
    TESTING = False


class TestingConfig(BaseConfig):
    """Automated tests: TESTING on, throwaway database file."""

    DEBUG = False
    TESTING = True
    SECRET_KEY = "testing-key"

    def __init__(self):
        folder = tempfile.mkdtemp(prefix="quiz-test-")
        self.DATABASE_PATH = os.path.join(folder, "quiz_system.db")


class ProductionConfig(BaseConfig):
    """Real deployment: debug off, secret key must come from the environment."""

    DEBUG = False
    TESTING = False
    SECRET_KEY = os.environ.get("SECRET_KEY")


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def create_app(config_name=None, test_config=None):
    """Build and return the Flask app.

    config_name is "development", "testing" or "production". It can also be a
    dictionary, which is treated as an override for the testing configuration.
    """
    if isinstance(config_name, dict):
        test_config = config_name
        config_name = "testing"

    if config_name is None:
        config_name = os.environ.get("APP_CONFIG", "development")

    if config_name not in CONFIGS:
        raise ValueError(
            "Unknown configuration %r. Use one of: %s"
            % (config_name, ", ".join(sorted(CONFIGS)))
        )

    config_class = CONFIGS[config_name]
    config_object = config_class() if config_class is TestingConfig else config_class

    app = Flask(__name__)
    app.config.from_object(config_object)

    if test_config:
        app.config.update(test_config)

    if config_name == "production" and not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be set for the production configuration.")

    models.DATABASE = app.config["DATABASE_PATH"]
    initialize_database()
    register_controllers(app)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=application.config["DEBUG"]
    )
