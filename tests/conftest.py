import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    """A test client on the testing configuration with its own database."""
    application = create_app("testing", {
        "DATABASE_PATH": str(tmp_path / "test.db"),
        "SECRET_KEY": "test-secret",
        "TEACHER_REGISTRATION_CODE": "test-teacher-code"
    })

    with application.test_client() as client:
        yield client


@pytest.fixture
def app(tmp_path):
    """The Flask app built with the testing configuration."""
    return create_app("testing", {
        "DATABASE_PATH": str(tmp_path / "test.db"),
        "TEACHER_REGISTRATION_CODE": "test-teacher-code"
    })
