from datetime import datetime, timedelta
import threading
import time

import models


def test_quiz_shows_navigation_and_timer(student, attempt):
    response = student.get(f"/attempt/{attempt[0]['id']}")
    assert response.status_code == 200
    assert b'id="previous"' in response.data
    assert b'id="next"' in response.data
    assert b'id="timer"' in response.data


def test_attempt_has_start_time_and_deadline(student, attempt):
    row, _ = attempt
    from controllers.quiz import remaining_seconds
    assert row["status"] == "in_progress"
    assert 0 < remaining_seconds(row, 15) <= 900


def test_answer_is_saved(student, attempt):
    row, questions = attempt
    response = student.post(f"/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    assert response.json["status"] == "active"
    answer = models.fetch_one("SELECT selected_option FROM answers WHERE attempt_id = ? AND question_id = ?", (row["id"], questions[0]["id"]))
    assert answer["selected_option"] == "B"


def test_navigation_restores_saved_answer(student, attempt):
    row, questions = attempt
    student.post(f"/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    response = student.get(f"/attempt/{row['id']}")
    assert b'value="B" checked' in response.data
    assert models.fetch_one("SELECT COUNT(*) AS total FROM attempts")["total"] == 1


def test_student_can_change_answer(student, attempt):
    row, questions = attempt
    url = f"/attempt/{row['id']}/answer"
    student.post(url, data={"question_id": questions[0]["id"], "selected_option": "A"})
    student.post(url, data={"question_id": questions[0]["id"], "selected_option": "B"})
    response = student.get(f"/attempt/{row['id']}")
    assert b'value="B" checked' in response.data


def test_manual_submission_grades_answers(student, attempt):
    row, questions = attempt
    response = student.post(f"/attempt/{row['id']}", data={"question_" + str(questions[0]["id"]): "B"}, follow_redirects=True)
    assert response.status_code == 200
    assert b"1/3" in response.data


def test_unanswered_questions_score_zero(student, attempt):
    row, _ = attempt
    response = student.post(f"/attempt/{row['id']}", follow_redirects=True)
    assert b"0/3" in response.data


def test_answer_cannot_change_after_submission(student, attempt):
    row, questions = attempt
    student.post(f"/attempt/{row['id']}", data={"question_" + str(questions[0]["id"]): "B"})
    student.post(f"/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "A"})
    answer = models.fetch_one("SELECT selected_option FROM answers WHERE attempt_id = ? AND question_id = ?", (row["id"], questions[0]["id"]))
    assert answer["selected_option"] == "B"


def test_submitting_twice_does_not_create_another_attempt(student, attempt):
    row, _ = attempt
    student.post(f"/attempt/{row['id']}")
    student.post(f"/attempt/{row['id']}")
    assert models.fetch_one("SELECT COUNT(*) AS total FROM attempts")["total"] == 1


def test_student_cannot_submit_another_students_attempt(student, attempt):
    row, _ = attempt
    student.get("/logout")
    student.post("/register", data={"name": "Other", "email": "other@example.com", "password": "password", "role": "student"})
    student.post("/login", data={"email": "other@example.com", "password": "password"})
    response = student.post(f"/attempt/{row['id']}/answer", data={"question_id": 1, "selected_option": "B"})
    assert response.status_code == 404
    assert models.fetch_one("SELECT status FROM attempts WHERE id = ?", (row["id"],))["status"] == "in_progress"


def test_expired_attempt_rejects_late_answer(student, attempt):
    row, questions = attempt
    models.execute("UPDATE attempts SET started_at = ? WHERE id = ?", ((datetime.now() - timedelta(minutes=20)).isoformat(), row["id"]))
    response = student.post(f"/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    assert response.json["status"] == "submitted"
    assert models.fetch_one("SELECT score FROM attempts WHERE id = ?", (row["id"],))["score"] == 0


def test_worker_submits_when_browser_is_closed(student, attempt):
    from controllers.quiz import start_expiry_worker
    row, questions = attempt
    student.post(f"/attempt/{row['id']}/answer", data={"question_id": questions[0]["id"], "selected_option": "B"})
    models.execute("UPDATE attempts SET started_at = ? WHERE id = ?", ((datetime.now() - timedelta(minutes=20)).isoformat(), row["id"]))
    stop_event = threading.Event()
    worker = start_expiry_worker(stop_event)
    try:
        for _ in range(30):
            result = models.fetch_one("SELECT status, score FROM attempts WHERE id = ?", (row["id"],))
            if result["status"] == "submitted":
                break
            time.sleep(0.1)
        assert result["status"] == "submitted"
        assert result["score"] == 1
    finally:
        stop_event.set()
        worker.join(timeout=3)
