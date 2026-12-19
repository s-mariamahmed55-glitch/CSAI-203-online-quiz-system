from threading import Lock
from patterns.strategy import MultipleChoiceStrategy


class GradingService:
    _instance = None
    _lock = Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)

        return cls._instance

    def grade(self, answers, strategy=None):
        if strategy is None:
            strategy = MultipleChoiceStrategy()

        return strategy.calculate(answers)