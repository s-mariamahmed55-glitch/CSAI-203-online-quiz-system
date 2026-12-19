import models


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


def filter_page(client, query):
    return client.get("/student?" + query, follow_redirects=True)


def test_minimum_duration_only(client):
    teacher(client)
    make_quiz(client, "Short Quiz", 5)
    make_quiz(client, "Medium Quiz", 10)
    make_quiz(client, "Long Quiz", 30)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=10").data

    assert b"Medium Quiz" in body
    assert b"Long Quiz" in body
    assert b"Short Quiz" not in body


def test_maximum_duration_only(client):
    teacher(client)
    make_quiz(client, "Short Quiz", 5)
    make_quiz(client, "Medium Quiz", 10)
    make_quiz(client, "Long Quiz", 30)
    client.get("/logout")

    student(client)
    body = filter_page(client, "max_duration=10").data

    assert b"Short Quiz" in body
    assert b"Medium Quiz" in body
    assert b"Long Quiz" not in body


def test_minimum_and_maximum_together(client):
    teacher(client)
    make_quiz(client, "Short Quiz", 5)
    make_quiz(client, "Medium Quiz", 10)
    make_quiz(client, "Long Quiz", 30)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=8&max_duration=15").data

    assert b"Medium Quiz" in body
    assert b"Short Quiz" not in body
    assert b"Long Quiz" not in body


def test_non_numeric_duration_is_rejected(client):
    teacher(client)
    make_quiz(client, "Medium Quiz", 10)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=ten").data

    assert b"Minimum duration must be a whole number of minutes." in body
    assert b"Fix the duration values above" in body


def test_negative_duration_is_rejected(client):
    teacher(client)
    make_quiz(client, "Medium Quiz", 10)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=-5").data

    assert b"Minimum duration cannot be negative." in body


def test_minimum_greater_than_maximum_is_rejected(client):
    teacher(client)
    make_quiz(client, "Medium Quiz", 10)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=30&max_duration=5").data

    assert b"Minimum duration cannot be greater than maximum duration." in body


def test_filter_works_together_with_the_title_search(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz", 5)
    make_quiz(client, "Python Advanced Quiz", 30)
    make_quiz(client, "Database Midterm", 5)
    client.get("/logout")

    student(client)
    body = filter_page(client, "q=python&min_duration=10").data

    assert b"Python Advanced Quiz" in body
    assert b"Python Basics Quiz" not in body
    assert b"Database Midterm" not in body


def test_unpublished_quiz_never_appears_even_when_the_duration_matches(client):
    teacher(client)
    make_quiz(client, "Published Quiz", 10)
    make_quiz(client, "Draft Quiz", 10, publish=False)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=5&max_duration=15").data

    assert b"Published Quiz" in body
    assert b"Draft Quiz" not in body


def test_no_match_message_mentions_the_duration_filter(client):
    teacher(client)
    make_quiz(client, "Medium Quiz", 10)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=100").data

    assert b"No published quizzes have a duration of 100 minutes or more." in body
    assert b"Medium Quiz" not in body


def test_no_match_message_mentions_search_and_duration(client):
    teacher(client)
    make_quiz(client, "Python Basics Quiz", 10)
    client.get("/logout")

    student(client)
    body = filter_page(client, "q=python&max_duration=3").data

    assert b'No published quizzes match "python" with a duration' in body
    assert b"of 3 minutes or less" in body


def test_filter_values_stay_in_the_boxes(client):
    teacher(client)
    make_quiz(client, "Medium Quiz", 10)
    client.get("/logout")

    student(client)
    body = filter_page(client, "min_duration=8&max_duration=12").data

    assert b'value="8"' in body
    assert b'value="12"' in body
