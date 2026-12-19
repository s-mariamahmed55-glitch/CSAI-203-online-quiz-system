
import pytest
import models


@pytest.mark.parametrize(
    "selections, expected_score",
    [
        (["B", "B", "B"], 3),
        (["A", "A", "A"], 0),
        (["B", "A", "B"], 2),
        (["B", None, None], 1),
        ([None, None, None], 0),
        (["B", "A", None], 1)
    ]
)
def test_grading_accuracy(
    student, attempt, selections, expected_score
):
    row, questions = attempt
    attempt_id = row["id"]

    data = {
        f"question_{question['id']}": answer
        for question, answer in zip(questions, selections)
        if answer is not None
    }

    response = student.post(
        f"/attempt/{attempt_id}",
        data=data,
        follow_redirects=True
    )

    assert response.status_code == 200

    result = models.fetch_one(
        "SELECT * FROM attempts WHERE id = ?",
        (attempt_id,)
    )

    assert result["score"] == expected_score
    assert result["status"] == "submitted"

    saved = models.fetch_all(
        "SELECT question_id, selected_option "
        "FROM answers WHERE attempt_id = ?",
        (attempt_id,)
    )

    actual_answers = {
        answer["question_id"]: answer["selected_option"]
        for answer in saved
    }

    expected_answers = {
        question["id"]: answer
        for question, answer in zip(questions, selections)
        if answer is not None
    }

    assert actual_answers == expected_answers

    print(
        f"Expected: {expected_score}, "
        f"Actual: {result['score']}"
    )


def test_changed_answer_accuracy(student, attempt):
    row, questions = attempt
    attempt_id = row["id"]
    question_id = questions[0]["id"]

    for option in ["A", "B"]:
        response = student.post(
            f"/attempt/{attempt_id}/answer",
            data={
                "question_id": question_id,
                "selected_option": option
            }
        )

        assert response.status_code == 200
        assert response.json["status"] == "active"

    student.post(f"/attempt/{attempt_id}")

    result = models.fetch_one(
        "SELECT score FROM attempts WHERE id = ?",
        (attempt_id,)
    )

    answers = models.fetch_all(
        "SELECT selected_option FROM answers "
        "WHERE attempt_id = ? AND question_id = ?",
        (attempt_id, question_id)
    )

    assert len(answers) == 1
    assert answers[0]["selected_option"] == "B"
    assert result["score"] == 1
