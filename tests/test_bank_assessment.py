import time

from core.database import DatabaseConnection


def create_available_bank(client):
    client.post("/register", data={"name": "Instructor", "email": "teacher@example.com", "password": "password", "role": "instructor"})
    client.post("/login", data={"email": "teacher@example.com", "password": "password"})
    client.post("/banks/", data={"title": "Math Bank", "description": "Practice", "duration": "1"})
    connection = DatabaseConnection().get_connection()
    bank_id = connection.execute("SELECT id FROM question_banks WHERE title = ?", ("Math Bank",)).fetchone()[0]
    connection.close()
    for question in ("What is 2 + 2?", "What is 3 + 3?"):
        client.post(f"/banks/{bank_id}/questions/add", data={"question_text": question, "option_a": "No", "option_b": "Yes", "option_c": "Maybe", "option_d": "Other", "correct_option": "B"})
    client.post(f"/banks/{bank_id}/make-available")
    client.post("/logout")
    client.post("/register", data={"name": "Student", "email": "student@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "student@example.com", "password": "password"})
    return bank_id


def test_bank_assessment_saves_answers_when_returning(client):
    bank_id = create_available_bank(client)
    listing = client.get("/banks/assessments")
    assert b"Math Bank" in listing.data
    response = client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    assert b"What is 2 + 2?" in response.data
    assert b"What is 3 + 3?" in response.data
    assert b'id="previous"' in response.data
    assert b'id="next"' in response.data
    connection = DatabaseConnection().get_connection()
    attempt = connection.execute("SELECT * FROM attempts WHERE status = 'active'").fetchone()
    assert attempt["deadline"] - attempt["started_at"] == 60
    questions = connection.execute("SELECT * FROM questions WHERE quiz_id = ? ORDER BY id", (attempt["quiz_id"],)).fetchall()
    connection.close()
    client.post(f"/quizzes/attempt/{attempt['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    client.post(f"/quizzes/attempt/{attempt['id']}/answer", data={"question_id": questions[1]["id"], "selected_option": "A"})
    resumed = client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    assert b'value="B" checked' in resumed.data
    assert b'value="A" checked' in resumed.data
    connection = DatabaseConnection().get_connection()
    assert connection.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 1
    connection.close()


def test_bank_assessment_submit_grades_its_questions(client):
    bank_id = create_available_bank(client)
    client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    connection = DatabaseConnection().get_connection()
    attempt = connection.execute("SELECT * FROM attempts WHERE status = 'active'").fetchone()
    questions = connection.execute("SELECT id FROM questions WHERE quiz_id = ? ORDER BY id", (attempt["quiz_id"],)).fetchall()
    connection.close()
    response = client.post(f"/quizzes/attempt/{attempt['id']}/submit", data={"question_" + str(questions[0]["id"]): "B", "question_" + str(questions[1]["id"]): "A"}, follow_redirects=True)
    assert b"Math Bank" in response.data
    assert b"1 / 2" in response.data


def test_bank_assessment_submits_saved_answers_at_expiry(client):
    bank_id = create_available_bank(client)
    client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    connection = DatabaseConnection().get_connection()
    attempt = connection.execute("SELECT * FROM attempts WHERE status = 'active'").fetchone()
    question_id = connection.execute("SELECT id FROM questions WHERE quiz_id = ? ORDER BY id", (attempt["quiz_id"],)).fetchone()[0]
    connection.close()
    client.post(f"/quizzes/attempt/{attempt['id']}/answer", data={"question_id": question_id, "selected_option": "B"})
    connection = DatabaseConnection().get_connection()
    connection.execute("UPDATE attempts SET deadline = ? WHERE id = ?", (time.time() - 1, attempt["id"]))
    connection.commit()
    connection.close()
    from repositories.attempt_repository import AttemptRepository
    AttemptRepository().submit_expired()
    result = client.get(f"/results/{attempt['id']}")
    assert b"1 / 2" in result.data


def test_bank_assessment_requires_instructor_availability(client):
    bank_id = create_available_bank(client)
    connection = DatabaseConnection().get_connection()
    connection.execute("UPDATE question_banks SET available = 0 WHERE id = ?", (bank_id,))
    connection.commit()
    connection.close()
    assert client.post(f"/banks/{bank_id}/start").status_code == 404


def test_bank_assessment_cannot_be_opened_by_another_student(client):
    bank_id = create_available_bank(client)
    response = client.post(f"/banks/{bank_id}/start")
    assessment_url = response.headers["Location"]
    client.post("/logout")
    client.post("/register", data={"name": "Other", "email": "other@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "other@example.com", "password": "password"})
    assert client.get(assessment_url).status_code == 404


def test_existing_banks_are_preserved_when_availability_is_added(tmp_path, monkeypatch):
    import sqlite3

    database_path = tmp_path / "existing.db"
    connection = sqlite3.connect(database_path)
    connection.execute("CREATE TABLE question_banks (id INTEGER PRIMARY KEY, instructor_id INTEGER NOT NULL, title TEXT NOT NULL, description TEXT)")
    connection.execute("INSERT INTO question_banks (id, instructor_id, title) VALUES (1, 1, 'Existing bank')")
    connection.commit()
    connection.close()

    def get_test_connection(self):
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(DatabaseConnection, "get_connection", get_test_connection)
    DatabaseConnection().create_tables()
    connection = get_test_connection(None)
    bank = connection.execute("SELECT * FROM question_banks WHERE id = 1").fetchone()
    connection.close()
    assert bank["title"] == "Existing bank"
    assert bank["available"] == 0
    assert bank["duration"] == 15
