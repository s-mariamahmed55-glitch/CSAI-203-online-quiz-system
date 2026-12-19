# CSAI-203 Online Quiz System

CSAI 203 course project — integrated Flask MVC application.

## Features

- Student and teacher registration, login and logout.
- Teacher question banks, quiz creation, editing, publishing and deletion.
- Student quizzes and bank assessments, timed attempts, answer saving and automatic grading.
- Profiles, results, feedback and teacher grade reports.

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

The tests directory contains tests for quiz workflows, deletion, editing, assessments, profiles and feedback.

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
