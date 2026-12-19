# CSAI-203 Online Quiz System

CSAI 203 course project - Phase 4, Ahmed Magdy's part.

## Requirements implemented here

### FR4 - Quiz duration
- The instructor enters a positive number of minutes when creating a quiz.
- A duration of zero or a non-number is rejected.
- The duration is stored in the database and applied when a student starts the quiz.

### FR13 - Publish quiz
- The instructor has a dashboard listing published and unpublished quizzes.
- A quiz can be published only when it has at least one question and a positive duration.
- Publishing makes the quiz visible to students.
- Questions cannot be added to a quiz after it is published.

### FR14 - Take quiz
- The student dashboard lists published quizzes only.
- Starting a quiz creates an attempt and records the attempt start time.
- The questions and a countdown timer are shown.
- An unpublished quiz cannot be started.

### FR12 - Delete
- A teacher can delete a quiz they own, a question they own, and a question bank they own.
- Ownership is checked on every delete: another teacher's quiz, question or bank is never deleted.
- Deleting a quiz also removes its questions, its attempts and the answers in those attempts.
- A question that a student already answered cannot be deleted.
- A question or bank used by another teacher's bank cannot be deleted.
- Deleting a bank deletes the questions that lived only in that bank.
- Every delete is a POST request with a confirmation message shown on the page.

### FR21 - Search published quizzes
- The student dashboard has a search box that filters published quizzes by title.
- Matching is a partial title match and ignores upper and lower case.
- Only published quizzes can appear: the `published = 1` condition is inside the query, so an
  unpublished quiz never shows up even when its title matches.
- When nothing matches, the page says so; when the box is empty, every published quiz is listed.

### FR22 - Filter quizzes by duration
- The student dashboard has minimum and maximum duration boxes that work together with the
  title search from FR21.
- Values are validated: whole numbers only, no negatives, and the minimum cannot be greater
  than the maximum. A bad value gets a clear message and no results are shown until it is fixed.
- When nothing matches, the message says which filter excluded everything (the title, the
  duration range, or both).

## Application factory

`app.py` exposes `create_app(config_name)`. The three configurations live in one place:

| configuration | DEBUG | TESTING | database |
|---|---|---|---|
| development | True | False | `quiz_system.db` in the project folder |
| testing | False | True | a fresh temporary database per app |
| production | False | False | `DATABASE_PATH`, and it refuses to start without `SECRET_KEY` |

`python app.py` still runs the development server. `APP_CONFIG=production` switches the
configuration. Details: `docs/APP-FACTORY.md`.

## Blueprints

All routes are organised into Flask blueprints and registered in one place
(`controllers/__init__.py`):

| blueprint | file | routes |
|---|---|---|
| auth | controllers/auth.py | `/`, `/register`, `/login`, `/logout` |
| teacher | controllers/teacher.py | `/teacher`, `/quiz/create`, `/quiz/<id>/questions`, `/quiz/<id>/publish` |
| student | controllers/student.py | `/student` (with the FR21 search) |
| quiz | controllers/quiz.py | `/quiz/<id>/start`, `/attempt/<id>` |
| banks | controllers/banks.py | `/banks`, `/banks/<id>/questions` |
| deletions | controllers/deletions.py | `/quiz/<id>/delete`, `/question/<id>/delete`, `/banks/<id>/delete` |

## Technologies
Python, Flask, SQLite, HTML, CSS, JavaScript, Pytest, Docker

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Then open the address printed in the terminal (normally http://127.0.0.1:5000).

## Configuration

Copy `.env.example` to `.env` and change what you need:

| variable | meaning | default |
|---|---|---|
| APP_CONFIG | which configuration to use: development, testing or production | `development` |
| SECRET_KEY | signs the session cookie | development key (required in production) |
| TEACHER_REGISTRATION_CODE | code needed to register as a teacher | `teacher-demo-203` |
| HOST | address the server listens on | `127.0.0.1` |
| PORT | port | `5000` |
| DATABASE_PATH | SQLite file (testing uses a temporary one) | `quiz_system.db` |

## Docker

```bash
docker build -t csai203-quiz .
docker run -e SECRET_KEY="a-long-random-string" -p 5000:5000 csai203-quiz
```

The image runs the production configuration, which refuses to start without
`SECRET_KEY`. Then open http://127.0.0.1:5000. Inside the container the app
listens on `0.0.0.0:5000` and the database lives at `/app/data/quiz_system.db`.
To keep the database between runs, mount a volume:

```bash
docker run -e SECRET_KEY="a-long-random-string" -p 5000:5000 -v quizdata:/app/data csai203-quiz
```

## Seed data

```bash
python seed.py
```

Creates a teacher `teacher@example.com` / `pass1234`, a question bank with 2
questions, and a published quiz with 2 questions. It does nothing if the
database already has users. Schema and seed details: `docs/DATABASE.md`.

## Run the tests

```bash
python -m pytest tests -q
```

`tests/test_phase4.py` covers FR4, FR13 and FR14.
`tests/test_fr12_delete.py` covers deletion and ownership.
`tests/test_fr21_search.py` covers the FR21 search.
`tests/test_fr22_filter.py` covers the duration filter.
`tests/test_config.py` covers the factory and the three configurations.

## Project layout

```
app.py                    application factory and configurations
models.py                 database connection, tables, small helpers
seed.py                   demo data
controllers/              auth, teacher, student, quiz, banks, deletions
templates/                HTML pages
static/css/               stylesheet
static/js/timer.js        countdown timer used on the take-quiz page
tests/                    phase 4, FR12 and FR21 tests
docs/DATABASE.md          schema and seed documentation
docs/USE-CASES.md         use case text for FR21 and FR22, route table
docs/APP-FACTORY.md       factory and the three configurations
Dockerfile                container image
.env.example              configuration template
```

## Note
This is an academic demonstration project. A real deployment needs a strong secret key and HTTPS.
