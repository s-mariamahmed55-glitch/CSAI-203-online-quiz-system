import models
import pytest

from app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_file = tmp_path / "test.db"
    monkeypatch.setattr(models, "DATABASE", database_file)

    models.initialize_database()

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret",
        "TEACHER_REGISTRATION_CODE": "test-teacher-code"
    })

    with app.test_client() as client:
        yield client


def register(client, name, email, role, teacher_code=""):
    return client.post("/register", data={
        "name": name,
        "email": email,
        "password": "password123",
        "role": role,
        "teacher_code": teacher_code
    }, follow_redirects=True)


def login(client, email):
    return client.post("/login", data={
        "email": email,
        "password": "password123"
    }, follow_redirects=True)


def teacher(client):
    register(client, "Teacher", "teacher@test.com", "teacher", "test-teacher-code")
    login(client, "teacher@test.com")


def student(client):
    register(client, "Student", "student@test.com", "student")
    login(client, "student@test.com")


def make_quiz(client, title, publish=True):
    client.post("/quiz/create", data={
        "title": title, "description": "", "duration": "10"
    }, follow_redirects=True)
    quiz = models.fetch_one("SELECT * FROM quizzes WHERE title=?", (title,))

    client.post(f"/quiz/{quiz['id']}/questions", data={
        "question_text": "Q for " + title, "option_a": "a", "option_b": "b",
        "option_c": "c", "option_d": "d", "correct_answer": "A"
    }, follow_redirects=True)

    if publish:
        client.post(f"/quiz/{quiz['id']}/publish")

    return quiz


def search(client, term):
    return client.get("/student?q=" + term, follow_redirects=True)


def test_search_finds_published_quiz_by_partial_title(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz")
    make_quiz(client, "Database Midterm")
    client.get("/logout")

    student(client)
    response = search(client, "basics")

    assert b"Python Basics Quiz" in response.data
    assert b"Database Midterm" not in response.data


def test_unpublished_quiz_never_appears_in_search(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz")
    make_quiz(client, "Python Basics Draft", publish=False)
    client.get("/logout")

    student(client)
    response = search(client, "python basics")

    assert b"Python Basics Quiz" in response.data
    assert b"Python Basics Draft" not in response.data


def test_search_without_matches_shows_message(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz")
    client.get("/logout")

    student(client)
    response = search(client, "chemistry")

    assert b"No published quizzes match" in response.data
    assert b"Python Basics Quiz" not in response.data


def test_empty_search_lists_all_published_quizzes(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz")
    make_quiz(client, "Database Midterm")
    make_quiz(client, "Hidden Draft", publish=False)
    client.get("/logout")

    student(client)
    response = client.get("/student", follow_redirects=True)

    assert b"Python Basics Quiz" in response.data
    assert b"Database Midterm" in response.data
    assert b"Hidden Draft" not in response.data
    assert b"No published quizzes are available" not in response.data


def test_search_box_keeps_the_typed_term(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz")
    client.get("/logout")

    student(client)
    response = search(client, "basics")

    assert b'value="basics"' in response.data


def test_wildcard_characters_are_treated_as_text(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz")
    client.get("/logout")

    student(client)
    response = search(client, "%")

    assert b"No published quizzes match" in response.data


def test_teacher_dashboard_still_lists_all_own_quizzes(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz")
    make_quiz(client, "Python Basics Draft", publish=False)

    response = client.get("/teacher", follow_redirects=True)

    assert b"Python Basics Quiz" in response.data
    assert b"Python Basics Draft" in response.data
    assert b"Not published" in response.data
