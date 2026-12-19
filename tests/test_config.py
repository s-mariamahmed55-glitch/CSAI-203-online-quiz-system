import os

import pytest

import app as app_module
from app import create_app, CONFIGS


def test_the_three_configurations_exist():
    assert set(CONFIGS) == {"development", "testing", "production"}


def test_development_configuration(tmp_path):
    application = create_app("development", {
        "DATABASE_PATH": str(tmp_path / "dev.db")
    })

    assert application.config["DEBUG"] is True
    assert application.config["TESTING"] is False
    assert application.config["DATABASE_PATH"] == str(tmp_path / "dev.db")
    assert application.config["TEACHER_REGISTRATION_CODE"]


def test_testing_configuration_uses_its_own_database():
    application = create_app("testing")

    assert application.config["TESTING"] is True
    assert application.config["DEBUG"] is False
    assert application.config["DATABASE_PATH"].endswith("quiz_system.db")
    assert application.config["DATABASE_PATH"] != os.path.join(
        app_module.PROJECT_FOLDER, "quiz_system.db"
    )
    assert os.path.exists(application.config["DATABASE_PATH"])


def test_two_testing_apps_get_two_databases():
    first = create_app("testing")
    second = create_app("testing")

    assert first.config["DATABASE_PATH"] != second.config["DATABASE_PATH"]


def test_production_configuration(monkeypatch, tmp_path):
    monkeypatch.setattr(app_module.ProductionConfig, "SECRET_KEY", "a-real-key")

    application = create_app("production", {
        "DATABASE_PATH": str(tmp_path / "prod.db")
    })

    assert application.config["DEBUG"] is False
    assert application.config["TESTING"] is False
    assert application.config["SECRET_KEY"] == "a-real-key"


def test_production_requires_a_secret_key(monkeypatch):
    monkeypatch.setattr(app_module.ProductionConfig, "SECRET_KEY", None)

    with pytest.raises(RuntimeError):
        create_app("production")


def test_unknown_configuration_is_refused():
    with pytest.raises(ValueError):
        create_app("staging")


def test_default_configuration_is_development(tmp_path, monkeypatch):
    monkeypatch.delenv("APP_CONFIG", raising=False)

    application = create_app(None, {"DATABASE_PATH": str(tmp_path / "default.db")})

    assert application.config["DEBUG"] is True


def test_factory_can_be_called_twice():
    first = create_app("testing")
    second = create_app("testing")

    assert first is not second
    assert first.test_client().get("/").status_code == 200
    assert second.test_client().get("/").status_code == 200
