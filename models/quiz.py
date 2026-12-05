class Quiz:
    def __init__(self, id, title):
        self.id = id
        self.title = title


class Question:
    def __init__(self, id, quiz_id, question_text, option_a, option_b, option_c, option_d, correct_option):
        self.id = id
        self.quiz_id = quiz_id
        self.question_text = question_text
        self.option_a = option_a
        self.option_b = option_b
        self.option_c = option_c
        self.option_d = option_d
        self.correct_option = correct_option
