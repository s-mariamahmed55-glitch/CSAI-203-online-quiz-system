
import models
from werkzeug.security import check_password_hash


def test_password_is_hashed(client):
    password = "password123"

    client.post(
        "/register",
        data={
            "name": "Security Student",
            "email": "security@test.com",
            "password": password,
            "role": "student"
        }
    )

    user = models.fetch_one(
        "SELECT * FROM users WHERE email = ?",
        ("security@test.com",)
    )

    assert user is not None
    assert user["password_hash"] != password
    assert check_password_hash(
        user["password_hash"], password
    )


def test_invalid_login(client):
    client.post(
        "/register",
        data={
            "name": "Student",
            "email": "login@test.com",
            "password": "correctpassword",
            "role": "student"
        }
    )

    client.post(
        "/login",
        data={
            "email": "login@test.com",
            "password": "wrongpassword"
        }
    )

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_unauthenticated_access(client):
    protected_routes = [
        "/student",
        "/teacher",
        "/profile",
        "/results",
        "/quiz/create"
    ]

    for route in protected_routes:
        response = client.get(route)

        assert response.status_code == 302
        assert "/login" in response.location


def test_student_cannot_access_teacher_dashboard(student):
    response = student.get("/teacher")

    assert response.status_code == 302
    assert response.location.endswith("/student")


def test_student_cannot_create_quiz(student):
    response = student.post(
        "/quiz/create",
        data={
            "title": "Unauthorized Quiz",
            "duration": "10"
        }
    )

    assert response.status_code == 302

    quiz = models.fetch_one(
        "SELECT * FROM quizzes WHERE title = ?",
        ("Unauthorized Quiz",)
    )

    assert quiz is None


def test_teacher_cannot_take_quiz(client):
    client.post(
        "/register",
        data={
            "name": "Teacher",
            "email": "teacher-security@test.com",
            "password": "password123",
            "role": "teacher",
            "teacher_code": "teacher-code"
        }
    )

    response = client.post(
        "/login",
        data={
            "email": "teacher-security@test.com",
            "password": "password123"
        }
    )

    assert response.location.endswith("/teacher")

    response = client.get("/student")

    assert response.status_code == 302
    assert response.location.endswith("/teacher")

    response = client.post("/quiz/1/start")

    assert response.status_code == 302
    assert response.location.endswith("/teacher")

    attempts = models.fetch_all(
        "SELECT * FROM attempts"
    )

    assert len(attempts) == 0


def test_student_cannot_view_another_students_results(
    student, attempt
):
    row, questions = attempt
    attempt_id = row["id"]

    student.post(
        f"/attempt/{attempt_id}",
        data={
            f"question_{questions[0]['id']}": "B"
        }
    )

    response = student.get(f"/results/{attempt_id}")
    assert response.status_code == 200

    student.get("/logout")

    student.post(
        "/register",
        data={
            "name": "Another Student",
            "email": "another@test.com",
            "password": "password123",
            "role": "student"
        }
    )

    student.post(
        "/login",
        data={
            "email": "another@test.com",
            "password": "password123"
        }
    )

    response = student.get(f"/results/{attempt_id}")

    assert response.status_code == 404


def test_logout_removes_session(student):
    student.get("/logout")

    with student.session_transaction() as session:
        assert "user_id" not in session

    response = student.get("/student")

    assert response.status_code == 302
    assert "/login" in response.location


def test_duplicate_email_rejected(client):
    data = {
        "name": "Student",
        "email": "duplicate@test.com",
        "password": "password123",
        "role": "student"
    }

    client.post("/register", data=data)
    client.post("/register", data=data)

    users = models.fetch_all(
        "SELECT * FROM users WHERE email = ?",
        ("duplicate@test.com",)
    )

    assert len(users) == 1


def test_sql_injection_login(client):
    response = client.post(
        "/login",
        data={
            "email": "' OR 1=1 --",
            "password": "anything"
        }
    )

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "user_id" not in session
