from abc import ABC, abstractmethod


class GradingStrategy(ABC):

    @abstractmethod
    def calculate(self, answers):
        pass


class MultipleChoiceStrategy(GradingStrategy):

    def calculate(self, answers):
        return sum(
            1 for answer in answers
            if answer["selected_option"] is not None
            and answer["selected_option"] == answer["correct_answer"]
        )


class PercentageStrategy(GradingStrategy):

    def calculate(self, answers):
        if not answers:
            return 0

        score = MultipleChoiceStrategy().calculate(answers)

        return round(score / len(answers) * 100, 2)