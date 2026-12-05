from repositories.attempt_repository import AttemptRepository
from repositories.quiz_repository import QuizRepository
from repositories.user_repository import UserRepository


class RepositoryFactory:
    @staticmethod
    def get_repository(entity_type):
        if entity_type == "user":
            return UserRepository()
        if entity_type == "quiz":
            return QuizRepository()
        if entity_type == "attempt":
            return AttemptRepository()
        raise ValueError("Unknown repository type")
