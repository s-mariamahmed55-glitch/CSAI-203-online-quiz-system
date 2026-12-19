import threading
import time

from core.database import DatabaseConnection


def test_quiz_shows_navigation_and_timer(student):
    response = student.get("/quizzes/1")
    assert response.status_code == 200
    assert b'id="previous"' in response.data
    assert b'id="next"' in response.data
    assert b'id="timer"' in response.data


def test_attempt_has_start_time_and_deadline(student, attempt):
    row, _ = attempt
    assert row["status"] == "active"
    assert row["deadline"] - row["started_at"] == 15 * 60


def test_answer_is_saved(student, attempt):
    row, questions = attempt
    response = student.post(f"/quizzes/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    assert response.json["status"] == "active"
    connection = DatabaseConnection().get_connection()
    answer = connection.execute("SELECT selected_option FROM answers WHERE attempt_id = ? AND question_id = ?", (row["id"], questions[0]["id"])).fetchone()
    connection.close()
    assert answer["selected_option"] == "B"


def test_navigation_restores_saved_answer(student, attempt):
    row, questions = attempt
    student.post(f"/quizzes/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    response = student.get("/quizzes/1")
    assert b'value="B" checked' in response.data
    connection = DatabaseConnection().get_connection()
    assert connection.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 1
    connection.close()


def test_student_can_change_answer(student, attempt):
    row, questions = attempt
    url = f"/quizzes/attempt/{row['id']}/answer"
    student.post(url, data={"question_id": questions[0]["id"], "selected_option": "A"})
    student.post(url, data={"question_id": questions[0]["id"], "selected_option": "B"})
    response = student.get("/quizzes/1")
    assert b'value="B" checked' in response.data


def test_manual_submission_grades_answers(student, attempt):
    row, questions = attempt
    response = student.post(f"/quizzes/attempt/{row['id']}/submit", data={"question_" + str(questions[0]["id"]): "B"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"1 / 3" in response.data


def test_unanswered_questions_score_zero(student, attempt):
    row, _ = attempt
    response = student.post(f"/quizzes/attempt/{row['id']}/submit", follow_redirects=True)
    assert b"0 / 3" in response.data


def test_answer_cannot_change_after_submission(student, attempt):
    row, questions = attempt
    url = f"/quizzes/attempt/{row['id']}"
    student.post(url + "/submit", data={"question_" + str(questions[0]["id"]): "B"})
    student.post(url + "/answer", data={"question_id": questions[0]["id"], "selected_option": "A"})
    connection = DatabaseConnection().get_connection()
    answer = connection.execute("SELECT selected_option FROM answers WHERE attempt_id = ? AND question_id = ?", (row["id"], questions[0]["id"])).fetchone()
    connection.close()
    assert answer["selected_option"] == "B"


def test_submitting_twice_does_not_create_another_attempt(student, attempt):
    row, _ = attempt
    url = f"/quizzes/attempt/{row['id']}/submit"
    student.post(url)
    student.post(url)
    connection = DatabaseConnection().get_connection()
    count = connection.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
    connection.close()
    assert count == 1


def test_student_cannot_submit_another_students_attempt(student, attempt):
    row, _ = attempt
    student.post("/logout")
    student.post("/register", data={"name": "Other", "email": "other@example.com", "password": "password", "role": "student"})
    student.post("/login", data={"email": "other@example.com", "password": "password"})
    response = student.post(f"/quizzes/attempt/{row['id']}/submit")
    assert response.status_code == 404
    connection = DatabaseConnection().get_connection()
    status = connection.execute("SELECT status FROM attempts WHERE id = ?", (row["id"],)).fetchone()[0]
    connection.close()
    assert status == "active"


def test_expired_attempt_rejects_late_answer(student, attempt):
    row, questions = attempt
    connection = DatabaseConnection().get_connection()
    connection.execute("UPDATE attempts SET deadline = ? WHERE id = ?", (time.time() - 1, row["id"]))
    connection.commit()
    connection.close()
    response = student.post(f"/quizzes/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    assert response.json["status"] == "submitted"
    assert b"0 / 3" in student.get(response.json["result_url"]).data


def test_worker_submits_when_browser_is_closed(student, attempt):
    from app import start_expiry_worker

    row, questions = attempt
    student.post(f"/quizzes/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    connection = DatabaseConnection().get_connection()
    connection.execute("UPDATE attempts SET deadline = ? WHERE id = ?", (time.time() - 1, row["id"]))
    connection.commit()
    connection.close()
    stop_event = threading.Event()
    worker = start_expiry_worker(stop_event)
    try:
        for _ in range(30):
            connection = DatabaseConnection().get_connection()
            result = connection.execute("SELECT status, score FROM attempts WHERE id = ?", (row["id"],)).fetchone()
            connection.close()
            if result["status"] == "submitted":
                break
            time.sleep(0.1)
        assert result["status"] == "submitted"
        assert result["score"] == 1
        assert b"Python Basics Quiz: 1 / 3" in student.get("/quizzes/").data
    finally:
        stop_event.set()
        worker.join(timeout=3)
