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


def make_quiz(client, title, duration, publish=True):
    client.post("/quiz/create", data={
        "title": title, "description": "", "duration": str(duration)
    }, follow_redirects=True)
    quiz = models.fetch_one("SELECT * FROM quizzes WHERE title=?", (title,))

    client.post(f"/quiz/{quiz['id']}/questions", data={
        "question_text": "Q for " + title, "option_a": "a", "option_b": "b",
        "option_c": "c", "option_d": "d", "correct_answer": "A"
    }, follow_redirects=True)

    if publish:
        client.post(f"/quiz/{quiz['id']}/publish")

    return quiz


def five_ten_fifteen_thirty(client):
    make_quiz(client, "Five Minute Quiz", 5)
    make_quiz(client, "Ten Minute Quiz", 10)
    make_quiz(client, "Fifteen Minute Quiz", 15)
    make_quiz(client, "Thirty Minute Quiz", 30)
    make_quiz(client, "Long Quiz", 45)


def page(client, query=""):
    return client.get("/student" + query, follow_redirects=True)


def test_choosing_a_duration_shows_only_that_duration(client):
    teacher(client)
    five_ten_fifteen_thirty(client)
    client.get("/logout")

    student(client)
    body = page(client, "?duration=10").data

    assert b"Ten Minute Quiz" in body
    assert b"Five Minute Quiz" not in body
    assert b"Fifteen Minute Quiz" not in body
    assert b"Thirty Minute Quiz" not in body


def test_thirty_plus_shows_thirty_minutes_and_longer(client):
    teacher(client)
    five_ten_fifteen_thirty(client)
    client.get("/logout")

    student(client)
    body = page(client, "?duration=30").data

    assert b"Thirty Minute Quiz" in body
    assert b"Long Quiz" in body
    assert b"Fifteen Minute Quiz" not in body
    assert b"Ten Minute Quiz" not in body


def test_any_duration_lists_every_published_quiz(client):
    teacher(client)
    five_ten_fifteen_thirty(client)
    client.get("/logout")

    student(client)
    for query in ("", "?duration=any"):
        body = page(client, query).data
        assert b"Five Minute Quiz" in body
        assert b"Ten Minute Quiz" in body
        assert b"Fifteen Minute Quiz" in body
        assert b"Thirty Minute Quiz" in body
        assert b"Long Quiz" in body


def test_duration_filter_works_together_with_the_title_search(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz", 10)
    make_quiz(client, "Python Advanced Quiz", 30)
    make_quiz(client, "Database Midterm", 10)
    client.get("/logout")

    student(client)
    body = page(client, "?q=python&duration=30").data

    assert b"Python Advanced Quiz" in body
    assert b"Python Basics Quiz" not in body
    assert b"Database Midterm" not in body


def test_no_matches_shows_a_message(client):
    teacher(client)
    make_quiz(client, "Ten Minute Quiz", 10)
    client.get("/logout")

    student(client)
    body = page(client, "?duration=15").data

    assert b"No published quizzes have a duration" in body
    assert b"Ten Minute Quiz" not in body


def test_no_matches_message_mentions_search_and_duration(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz", 10)
    client.get("/logout")

    student(client)
    body = page(client, "?q=python&duration=30").data

    assert b'No published quizzes match "python"' in body
    assert b"30+ minutes" in body
    assert b"Python Basics Quiz" not in body


def test_invalid_filter_value_falls_back_to_all(client):
    teacher(client)
    five_ten_fifteen_thirty(client)
    client.get("/logout")

    student(client)
    body = page(client, "?duration=banana").data

    assert b"Five Minute Quiz" in body
    assert b"Ten Minute Quiz" in body
    assert b"Fifteen Minute Quiz" in body
    assert b"Thirty Minute Quiz" in body
    assert b"Long Quiz" in body


def test_unpublished_quiz_never_appears(client):
    teacher(client)
    make_quiz(client, "Published Quiz", 10)
    make_quiz(client, "Draft Quiz", 10, publish=False)
    client.get("/logout")

    student(client)
    body = page(client, "?duration=10").data

    assert b"Published Quiz" in body
    assert b"Draft Quiz" not in body


def test_private_bank_assessment_never_appears(client):
    teacher(client)
    client.post("/banks", data={"title": "Math Bank", "description": "Practice"})
    bank = models.fetch_one("SELECT * FROM question_banks WHERE title = ?", ("Math Bank",))
    client.post(f"/banks/{bank['id']}/questions", data={
        "question_text": "What is 2 + 2?", "option_a": "No", "option_b": "Yes",
        "option_c": "Maybe", "option_d": "Other", "correct_answer": "B"
    })
    client.post(f"/banks/{bank['id']}/make-available", data={"duration": "10"})
    client.get("/logout")

    student(client)
    client.post(f"/banks/{bank['id']}/start", follow_redirects=True)

    for query in ("", "?duration=any", "?duration=10", "?q=math", "?q=math&duration=10"):
        body = page(client, query).data
        assert b"Math Bank" not in body, query


def test_chosen_option_stays_selected_after_reload(client):
    teacher(client)
    make_quiz(client, "Ten Minute Quiz", 10)
    client.get("/logout")

    student(client)
    body = page(client, "?duration=15").data

    assert b'<option value="15"' in body
    assert b'value="15"\n                        selected' in body or b'value="15" selected' in body


def test_any_is_selected_by_default(client):
    teacher(client)
    make_quiz(client, "Ten Minute Quiz", 10)
    client.get("/logout")

    student(client)
    body = page(client).data

    assert b'value="any"' in body
    assert b'Filtered by duration' not in body


def test_search_box_still_keeps_the_typed_term(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz", 10)
    client.get("/logout")

    student(client)
    body = page(client, "?q=basics&duration=any").data

    assert b'value="basics"' in body


def test_saved_quizzes_still_work_with_a_duration_filter(client):
    teacher(client)
    quiz = make_quiz(client, "Ten Minute Quiz", 10)
    client.get("/logout")

    student(client)
    page(client, "?duration=10")
    client.post(f"/quiz/{quiz['id']}/save", follow_redirects=True)

    saved = client.get("/saved-quizzes", follow_redirects=True).data
    assert b"Ten Minute Quiz" in saved

    filtered = page(client, "?duration=10").data
    assert b"Ten Minute Quiz" in filtered
    assert b"Save Quiz" in filtered
