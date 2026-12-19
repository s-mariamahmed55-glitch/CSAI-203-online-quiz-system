import unittest
from unittest.mock import patch, MagicMock
from flask import Flask

import models as models_pkg

if not hasattr(models_pkg, "get_db"):
    models_pkg.get_db = lambda: None
if not hasattr(models_pkg, "get_utc_now"):
    models_pkg.get_utc_now = lambda: ""

from repositories.attempt_repository import AttemptRepository
from models.quiz import Quiz
from routes.quiz import quiz_bp


class TestRepositoryAndExport(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["SECRET_KEY"] = "test-secret-key"
        self.app.register_blueprint(quiz_bp)
        self.client = self.app.test_client()

    @patch("repositories.attempt_repository.DatabaseConnection")
    def test_get_grades_for_quiz_repository(self, mock_db_cls):
        mock_conn = MagicMock()
        mock_db_cls.return_value.get_connection.return_value = mock_conn
        mock_conn.execute.return_value.fetchall.return_value = [
            {"student_name": "Ali", "score": 90, "correct_answers": 9, "question_count": 10}
        ]

        repo = AttemptRepository()
        grades = repo.get_grades_for_quiz(1)
        self.assertEqual(len(grades), 1)
        self.assertEqual(grades[0]["student_name"], "Ali")
        self.assertEqual(grades[0]["score"], 90)

    def test_export_grades_unauthenticated_returns_401(self):
        response = self.client.get("/quizzes/1/export-grades")
        self.assertEqual(response.status_code, 401)

    def test_export_grades_student_returns_403(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 2
            sess["role"] = "Student"
        response = self.client.get("/quizzes/1/export-grades")
        self.assertEqual(response.status_code, 403)

    @patch("repositories.quiz_repository.QuizRepository.get_by_id")
    def test_export_grades_other_instructor_returns_403(self, mock_get_quiz):
        mock_get_quiz.return_value = Quiz(id=1, title="Quiz 1", instructor_id=10)
        with self.client.session_transaction() as sess:
            sess["user_id"] = 20
            sess["role"] = "Instructor"
        response = self.client.get("/quizzes/1/export-grades")
        self.assertEqual(response.status_code, 403)

    @patch("repositories.attempt_repository.AttemptRepository.get_grades_for_quiz")
    @patch("repositories.quiz_repository.QuizRepository.get_by_id")
    def test_export_grades_owner_instructor_success_csv(self, mock_get_quiz, mock_get_grades):
        mock_get_quiz.return_value = Quiz(id=1, title="Quiz 1", instructor_id=10)
        mock_get_grades.return_value = [
            {"student_name": "Sara", "score": 85, "correct_answers": 17, "question_count": 20}
        ]
        with self.client.session_transaction() as sess:
            sess["user_id"] = 10
            sess["role"] = "Instructor"

        response = self.client.get("/quizzes/1/export-grades")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response.content_type)
        body = response.data.decode("utf-8")
        self.assertIn("Student Name,Submitted Score", body)
        self.assertIn("Sara,85", body)


if __name__ == "__main__":
    unittest.main()