
from time import perf_counter


def check_response(action, name):
    start = perf_counter()
    response = action()
    elapsed = perf_counter() - start

    print(f"{name}: {elapsed:.4f} seconds")

    assert response.status_code == 200
    assert elapsed <= 2.0, f"{name} exceeded 2 seconds"

    return response


def test_homepage_response_time(client):
    check_response(
        lambda: client.get("/"),
        "Homepage"
    )


def test_dashboard_response_time(student):
    check_response(
        lambda: student.get("/student"),
        "Student dashboard"
    )


def test_open_quiz_response_time(student):
    response = check_response(
        lambda: student.post(
            "/quiz/1/start",
            follow_redirects=True
        ),
        "Opening quiz"
    )

    assert b"Question 1" in response.data


def test_view_results_response_time(student, attempt):
    row, questions = attempt
    attempt_id = row["id"]

    student.post(
        f"/attempt/{attempt_id}",
        data={f"question_{questions[0]['id']}": "B"}
    )

    check_response(
        lambda: student.get(f"/results/{attempt_id}"),
        "Viewing results"
    )
