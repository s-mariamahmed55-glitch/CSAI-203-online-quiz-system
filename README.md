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
| SECRET_KEY | signs the session cookie | development key |
| TEACHER_REGISTRATION_CODE | code needed to register as a teacher | `teacher-demo-203` |
| HOST | address the server listens on | `127.0.0.1` |
| PORT | port | `5000` |
| FLASK_DEBUG | 1 = auto reload, 0 = off | `1` |
| DATABASE_PATH | SQLite file | `quiz_system.db` |

## Docker

```bash
docker build -t csai203-quiz .
docker run -p 5000:5000 csai203-quiz
```

Then open http://127.0.0.1:5000. Inside the container the app listens on
`0.0.0.0:5000` and the database lives at `/app/data/quiz_system.db`. To keep the
database between runs, mount a volume:

```bash
docker run -p 5000:5000 -v quizdata:/app/data csai203-quiz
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

## Project layout

```
app.py                    application entry point
models.py                 database connection, tables, small helpers
seed.py                   demo data
controllers/              auth, teacher, student, quiz, banks, deletions
templates/                HTML pages
static/css/               stylesheet
static/js/timer.js        countdown timer used on the take-quiz page
tests/                    phase 4 and FR12 tests
docs/DATABASE.md          schema and seed documentation
Dockerfile                container image
.env.example              configuration template
```

## Note
This is an academic demonstration project. A real deployment needs a strong secret key and HTTPS.
