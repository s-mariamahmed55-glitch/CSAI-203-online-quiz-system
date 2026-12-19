"""Single construction point for controller repositories."""

from .attempt_repository import AttemptRepository
from .quiz_repository import QuizRepository
from .user_repository import UserRepository


class RepositoryFactory:
    _repositories = {
        "user": UserRepository,
        "quiz": QuizRepository,
        "attempt": AttemptRepository,
    }

    @classmethod
    def get_repository(cls, entity_type):
        try:
            return cls._repositories[entity_type]()
        except KeyError as error:
            raise ValueError(f"Unknown repository type: {entity_type}") from error
