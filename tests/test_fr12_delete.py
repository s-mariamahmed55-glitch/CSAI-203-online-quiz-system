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


def teacher(client, email="teacher@test.com"):
    register(client, "Teacher", email, "teacher", "test-teacher-code")
    login(client, email)


def create_quiz(client, title="Test Quiz"):
    client.post("/quiz/create", data={
        "title": title, "description": "", "duration": "10"
    }, follow_redirects=True)
    return models.fetch_one("SELECT * FROM quizzes WHERE title=?", (title,))


def create_bank(client, title="Test Bank"):
    client.post("/banks", data={"title": title, "description": ""},
                follow_redirects=True)
    return models.fetch_one(
        "SELECT * FROM question_banks WHERE title=?", (title,)
    )


def add_bank_question(client, bank_id, text="Bank question?"):
    client.post(f"/banks/{bank_id}/questions", data={
        "question_text": text, "option_a": "a", "option_b": "b",
        "option_c": "c", "option_d": "d", "correct_answer": "A"
    }, follow_redirects=True)
    return models.fetch_one(
        "SELECT * FROM questions WHERE question_text=?", (text,)
    )


def count(table, where="1=1", values=()):
    return models.fetch_one(
        f"SELECT COUNT(*) AS total FROM {table} WHERE {where}", values
    )["total"]


def test_teacher_can_delete_own_quiz(client):
    teacher(client)
    quiz = create_quiz(client)
    client.post(f"/quiz/{quiz['id']}/questions", data={
        "question_text": "Q1", "option_a": "a", "option_b": "b",
        "option_c": "c", "option_d": "d", "correct_answer": "A"
    }, follow_redirects=True)

    response = client.post(f"/quiz/{quiz['id']}/delete", follow_redirects=True)

    assert b"Quiz deleted successfully" in response.data
    assert count("quizzes", "id=?", (quiz["id"],)) == 0
    assert count("questions", "quiz_id=?", (quiz["id"],)) == 0


def test_teacher_cannot_delete_another_teachers_quiz(client):
    teacher(client, "owner@test.com")
    quiz = create_quiz(client)
    client.get("/logout")

    teacher(client, "other@test.com")
    response = client.post(f"/quiz/{quiz['id']}/delete", follow_redirects=True)

    assert b"not found or not yours" in response.data
    assert count("quizzes", "id=?", (quiz["id"],)) == 1


def test_student_cannot_delete_a_quiz(client):
    teacher(client)
    quiz = create_quiz(client)
    client.get("/logout")

    register(client, "Student", "student@test.com", "student")
    login(client, "student@test.com")
    response = client.post(f"/quiz/{quiz['id']}/delete", follow_redirects=True)

    assert count("quizzes", "id=?", (quiz["id"],)) == 1
    assert b"Quiz deleted successfully" not in response.data


def test_teacher_can_delete_own_bank(client):
    teacher(client)
    bank = create_bank(client)
    add_bank_question(client, bank["id"])

    response = client.post(f"/banks/{bank['id']}/delete", follow_redirects=True)

    assert b"Question bank deleted successfully" in response.data
    assert count("question_banks", "id=?", (bank["id"],)) == 0
    assert count("questions", "question_text=?", ("Bank question?",)) == 0
    assert count("question_bank_questions", "bank_id=?", (bank["id"],)) == 0


def test_teacher_cannot_delete_another_teachers_bank(client):
    teacher(client, "owner@test.com")
    bank = create_bank(client)
    add_bank_question(client, bank["id"])
    client.get("/logout")

    teacher(client, "other@test.com")
    response = client.post(f"/banks/{bank['id']}/delete", follow_redirects=True)

    assert b"not found or not yours" in response.data
    assert count("question_banks", "id=?", (bank["id"],)) == 1
    assert count("questions", "question_text=?", ("Bank question?",)) == 1


def test_teacher_can_delete_own_question(client):
    teacher(client)
    quiz = create_quiz(client)
    client.post(f"/quiz/{quiz['id']}/questions", data={
        "question_text": "Q to delete", "option_a": "a", "option_b": "b",
        "option_c": "c", "option_d": "d", "correct_answer": "A"
    }, follow_redirects=True)
    question = models.fetch_one(
        "SELECT * FROM questions WHERE question_text=?", ("Q to delete",)
    )

    response = client.post(
        f"/question/{question['id']}/delete", follow_redirects=True
    )

    assert b"Question deleted successfully" in response.data
    assert count("questions", "id=?", (question["id"],)) == 0


def test_question_answered_by_a_student_cannot_be_deleted(client):
    teacher(client)
    quiz = create_quiz(client)
    client.post(f"/quiz/{quiz['id']}/questions", data={
        "question_text": "Answered question", "option_a": "a", "option_b": "b",
        "option_c": "c", "option_d": "d", "correct_answer": "A"
    }, follow_redirects=True)
    question = models.fetch_one(
        "SELECT * FROM questions WHERE question_text=?", ("Answered question",)
    )
    client.post(f"/quiz/{quiz['id']}/publish")
    client.get("/logout")

    register(client, "Student", "student@test.com", "student")
    login(client, "student@test.com")
    client.post(f"/quiz/{quiz['id']}/start")
    attempt = models.fetch_one(
        "SELECT * FROM attempts WHERE quiz_id=?", (quiz["id"],)
    )
    client.post(f"/attempt/{attempt['id']}",
                data={f"question_{question['id']}": "A"},
                follow_redirects=True)
    client.get("/logout")

    login(client, "teacher@test.com")
    response = client.post(
        f"/question/{question['id']}/delete", follow_redirects=True
    )

    assert b"has student answers" in response.data
    assert count("questions", "id=?", (question["id"],)) == 1


def test_deleting_a_quiz_removes_its_attempts_and_answers(client):
    teacher(client)
    quiz = create_quiz(client)
    client.post(f"/quiz/{quiz['id']}/questions", data={
        "question_text": "Attempt question", "option_a": "a", "option_b": "b",
        "option_c": "c", "option_d": "d", "correct_answer": "A"
    }, follow_redirects=True)
    question = models.fetch_one(
        "SELECT * FROM questions WHERE question_text=?", ("Attempt question",)
    )
    client.post(f"/quiz/{quiz['id']}/publish")
    client.get("/logout")

    register(client, "Student", "student@test.com", "student")
    login(client, "student@test.com")
    client.post(f"/quiz/{quiz['id']}/start")
    attempt = models.fetch_one(
        "SELECT * FROM attempts WHERE quiz_id=?", (quiz["id"],)
    )
    client.post(f"/attempt/{attempt['id']}",
                data={f"question_{question['id']}": "A"},
                follow_redirects=True)
    client.get("/logout")

    login(client, "teacher@test.com")
    client.post(f"/quiz/{quiz['id']}/delete", follow_redirects=True)

    assert count("quizzes", "id=?", (quiz["id"],)) == 0
    assert count("attempts", "quiz_id=?", (quiz["id"],)) == 0
    assert count("answers", "question_id=?", (question["id"],)) == 0
