# CSAI-203 Online Quiz System

CSAI 203 course project — integrated Flask MVC application.

## Features

- Student and teacher registration, login and logout.
- Teacher question banks, quiz creation, editing, publishing and deletion.
- Student quizzes and bank assessments, timed attempts, answer saving and automatic grading.
- Profiles, results, feedback and teacher grade reports.
- Repository pattern for shared SQLite user, quiz and submitted-attempt access.
- Teacher-owned grade-report CSV downloads (submitted attempts only).
- Student quiz search by title on the student dashboard, published quizzes only (FR21).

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

## Run the tests

```bash
python -m pytest tests -q
```

The tests directory contains tests for quiz workflows, deletion, editing, assessments, profiles, feedback and the FR21 search.
