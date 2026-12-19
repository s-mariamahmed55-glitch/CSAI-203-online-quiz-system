# Application factory and configurations

`app.py` no longer builds the app at import time. It exposes one function:

```python
from app import create_app

app = create_app("development")
```

`create_app(config_name=None, test_config=None)`

- `config_name`: `"development"`, `"testing"` or `"production"`. When it is left
  empty, the `APP_CONFIG` environment variable is used, and if that is empty the
  default is `"development"`.
- `test_config`: an optional dictionary of settings applied on top of the chosen
  configuration. This is how the tests give each test its own database.
- An unknown name raises `ValueError` that lists the valid names.

What the factory does, in order:

1. Picks the configuration class.
2. Creates the `Flask` app and loads the class with `app.config.from_object(...)`.
3. Applies `test_config` on top, when given.
4. Refuses to start the production configuration without a `SECRET_KEY`.
5. Points `models.DATABASE` at the configured database path.
6. Creates the tables.
7. Registers every blueprint through `controllers.register_controllers`.

## The three configurations

| setting | development | testing | production |
|---|---|---|---|
| DEBUG | True | False | False |
| TESTING | False | True | False |
| SECRET_KEY | env or a development default | `testing-key` | must come from the environment, otherwise `RuntimeError` |
| DATABASE_PATH | `quiz_system.db` in the project folder | a fresh temporary folder per app | `DATABASE_PATH` env, default `quiz_system.db` |
| TEACHER_REGISTRATION_CODE | env or `teacher-demo-203` | same as development | env or `teacher-demo-203` |

The testing configuration creates a new temporary folder every time it is built,
so two test apps never share a database and the project database is never
touched by the tests.

## Running each configuration

Development (what `python app.py` does):

```bash
python app.py
```

or, with the Flask CLI:

```bash
flask --app app run
```

Testing (what pytest uses):

```bash
python -m pytest tests -q
```

Production:

```bash
SECRET_KEY="a-long-random-string" APP_CONFIG=production python app.py
```

In Docker the image already sets `HOST=0.0.0.0`, `PORT=5000`, `FLASK_DEBUG=0`
and `DATABASE_PATH=/app/data/quiz_system.db`.

## Why a factory

- Tests can build several apps with different settings in one process.
- The production settings are checked before the server starts instead of
  failing later on a missing secret key.
- The same code runs locally, under pytest and in the container, with the
  differences living in one place.
