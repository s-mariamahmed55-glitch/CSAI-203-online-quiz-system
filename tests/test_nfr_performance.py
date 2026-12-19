
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import perf_counter

import models


def test_concurrent_students(client):
    app = client.application
    number_of_students = 10
    barrier = Barrier(number_of_students, timeout=30)

    questions = models.fetch_all(
        "SELECT id FROM questions "
        "WHERE quiz_id = 1 ORDER BY id"
    )

    for i in range(number_of_students):
        response = client.post(
            "/register",
            data={
                "name": f"Student {i}",
                "email": f"student{i}@test.com",
                "password": "password123",
                "role": "student"
            }
        )

        assert response.status_code == 302

        user = models.fetch_one(
            "SELECT id FROM users WHERE email = ?",
            (f"student{i}@test.com",)
        )

        assert user is not None

    def take_quiz(i):
        with app.test_client() as student:
            response = student.post(
                "/login",
                data={
                    "email": f"student{i}@test.com",
                    "password": "password123"
                }
            )

            assert response.status_code == 302
            assert response.location.endswith("/student")

            barrier.wait()
            start = perf_counter()

            response = student.post("/quiz/1/start")

            assert response.status_code == 302
            assert "/attempt/" in response.location

            attempt_url = response.location

            response = student.get(attempt_url)
            assert response.status_code == 200

            answers = {
                f"question_{q['id']}": "B"
                for q in questions
            }

            response = student.post(
                attempt_url,
                data=answers,
                follow_redirects=True
            )

            assert response.status_code == 200

            elapsed = perf_counter() - start

            return elapsed

    start = perf_counter()

    with ThreadPoolExecutor(
        max_workers=number_of_students
    ) as executor:
        times = list(
            executor.map(
                take_quiz,
                range(number_of_students)
            )
        )

    total_time = perf_counter() - start

    results = models.fetch_all(
        "SELECT * FROM attempts WHERE quiz_id = 1"
    )

    assert len(results) == number_of_students

    assert len({
        result["user_id"] for result in results
    }) == number_of_students

    for result in results:
        assert result["status"] == "submitted"
        assert result["score"] == len(questions)

    print(f"Concurrent students: {number_of_students}")
    print(f"Successful submissions: {len(results)}")
    print(f"Total execution time: {total_time:.4f}s")
    print(f"Average completion time: {sum(times)/len(times):.4f}s")
    print(f"Maximum completion time: {max(times):.4f}s")
