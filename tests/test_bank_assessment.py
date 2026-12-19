from datetime import datetime, timedelta

import models


def create_available_bank(client):
    client.post("/register", data={"name": "Instructor", "email": "teacher@example.com", "password": "password", "role": "teacher", "teacher_code": "teacher-code"})
    client.post("/login", data={"email": "teacher@example.com", "password": "password"})
    client.post("/banks", data={"title": "Math Bank", "description": "Practice"})
    bank = models.fetch_one("SELECT * FROM question_banks WHERE title = ?", ("Math Bank",))
    for text in ("What is 2 + 2?", "What is 3 + 3?"):
        client.post(f"/banks/{bank['id']}/questions", data={"question_text": text, "option_a": "No", "option_b": "Yes", "option_c": "Maybe", "option_d": "Other", "correct_answer": "B"})
    client.post(f"/banks/{bank['id']}/make-available", data={"duration": "1"})
    client.get("/logout")
    client.post("/register", data={"name": "Student", "email": "student@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "student@example.com", "password": "password"})
    return bank["id"]


def active_attempt():
    return models.fetch_one("SELECT * FROM attempts WHERE status = 'in_progress'")


def test_bank_assessment_saves_answers_when_returning(client):
    bank_id = create_available_bank(client)
    assert b"Math Bank" in client.get("/assessments").data
    page = client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    assert b"What is 2 + 2?" in page.data
    assert b"What is 3 + 3?" in page.data
    assert b'id="previous"' in page.data
    assert b'id="next"' in page.data
    attempt = active_attempt()
    questions = models.fetch_all("SELECT * FROM questions WHERE quiz_id = ? ORDER BY id", (attempt["quiz_id"],))
    client.post(f"/attempt/{attempt['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    client.post(f"/attempt/{attempt['id']}/answer", data={"question_id": questions[1]["id"], "selected_option": "A"})
    page = client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    assert b'value="B" checked' in page.data
    assert b'value="A" checked' in page.data
    assert models.fetch_one("SELECT COUNT(*) AS total FROM attempts")["total"] == 1


def test_bank_assessment_submit_grades_its_questions(client):
    bank_id = create_available_bank(client)
    client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    attempt = active_attempt()
    questions = models.fetch_all("SELECT * FROM questions WHERE quiz_id = ? ORDER BY id", (attempt["quiz_id"],))
    response = client.post(f"/attempt/{attempt['id']}", data={"question_" + str(questions[0]["id"]): "B", "question_" + str(questions[1]["id"]): "A"}, follow_redirects=True)
    assert b"1/2" in response.data


def test_bank_assessment_submits_saved_answers_at_expiry(client):
    from controllers.quiz import submit_expired_attempts
    bank_id = create_available_bank(client)
    client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    attempt = active_attempt()
    question = models.fetch_one("SELECT * FROM questions WHERE quiz_id = ?", (attempt["quiz_id"],))
    client.post(f"/attempt/{attempt['id']}/answer", data={"question_id": question["id"], "selected_option": "B"})
    models.execute("UPDATE attempts SET started_at = ? WHERE id = ?", ((datetime.now() - timedelta(minutes=2)).isoformat(), attempt["id"]))
    submit_expired_attempts()
    result = models.fetch_one("SELECT * FROM attempts WHERE id = ?", (attempt["id"],))
    assert result["status"] == "submitted"
    assert result["score"] == 1


def test_bank_assessment_requires_instructor_availability(client):
    bank_id = create_available_bank(client)
    models.execute("UPDATE question_banks SET available = 0 WHERE id = ?", (bank_id,))
    assert client.post(f"/banks/{bank_id}/start").status_code == 404


def test_bank_assessment_cannot_be_opened_by_another_student(client):
    bank_id = create_available_bank(client)
    client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    attempt = active_attempt()
    client.get("/logout")
    client.post("/register", data={"name": "Other", "email": "other@example.com", "password": "password", "role": "student"})
    client.post("/login", data={"email": "other@example.com", "password": "password"})
    response = client.post(f"/attempt/{attempt['id']}/answer", data={"question_id": 1, "selected_option": "B"})
    assert response.status_code == 404


def test_bank_assessment_keeps_question_snapshot(client):
    bank_id = create_available_bank(client)
    client.post(f"/banks/{bank_id}/start", follow_redirects=True)
    attempt = active_attempt()
    bank_question = models.fetch_one("SELECT question_id FROM question_bank_questions WHERE bank_id = ?", (bank_id,))
    models.execute("UPDATE questions SET question_text = ? WHERE id = ?", ("Changed original", bank_question["question_id"]))
    page = client.get(f"/attempt/{attempt['id']}")
    assert b"What is 2 + 2?" in page.data
