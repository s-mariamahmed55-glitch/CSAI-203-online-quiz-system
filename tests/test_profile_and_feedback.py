import os
import sys
import unittest
from unittest.mock import patch
from flask import Flask

src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
if src_path in sys.path:
    sys.path.remove(src_path)
sys.path.insert(0, src_path)

from controllers.profile_controller import profile_bp


class TestProfileAndFeedback(unittest.TestCase):
    def setUp(self):
        self.app = Flask(
            __name__,
            template_folder=os.path.abspath(
              os.path.join(os.path.dirname(__file__), '..', 'src', 'templates')
            )
        )
        self.app.config['TESTING'] = True
        self.app.config['SECRET_KEY'] = 'test-secret-key'
        self.app.register_blueprint(profile_bp)

        self.app.add_url_rule('/manage-banks', endpoint='bank.manage_banks', view_func=lambda: '')
        self.app.add_url_rule('/create-quiz', endpoint='quiz.create_quiz', view_func=lambda: '')
        self.app.add_url_rule('/list-quizzes', endpoint='quiz.list_quizzes', view_func=lambda: '')

        self.client = self.app.test_client()

    @patch('controllers.profile_controller.fetch_one')
    def test_profile_page_loads_fr7(self, mock_fetch_one):
        mock_fetch_one.return_value = {
            'id': 1,
            'name': 'Mariam Student',
            'email': 'mariam@university.edu',
            'role': 'Student'
        }
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
        response = self.client.get('/profile')
        self.assertIn(response.status_code, (200, 302))

    @patch('controllers.profile_controller.fetch_all')
    @patch('controllers.profile_controller.fetch_one')
    def test_results_page_loads_fr20(self, mock_fetch_one, mock_fetch_all):
        mock_fetch_one.return_value = {
            'id': 1,
            'name': 'Mariam Student',
            'email': 'mariam@university.edu',
            'role': 'Student'
        }
        mock_fetch_all.return_value = []
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
        response = self.client.get('/results')
        self.assertIn(response.status_code, (200, 302))

    @patch('controllers.profile_controller.execute')
    @patch('controllers.profile_controller.fetch_one')
    def test_feedback_route_exists_fr20(self, mock_fetch_one, mock_execute):
        mock_fetch_one.return_value = {
            'id': 1,
            'name': 'Dr. Ahmed',
            'email': 'ahmed@university.edu',
            'role': 'Instructor'
        }
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['role'] = 'Instructor'
        response = self.client.post(
            '/results/1/feedback',
            data={'feedback': 'Great work on Quiz 1!'},
            follow_redirects=False
        )
        self.assertNotIn(response.status_code, (404, 500))


if __name__ == '__main__':
    unittest.main()