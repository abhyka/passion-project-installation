"""A stand-in for a vision model, with fixed answers. It needs no download or GPU."""


class FakeModel:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.questions = []

    def load(self):
        pass

    def ask(self, image, question, max_tokens=150):
        """Same shape as the real ones: the text, its tokens and tokens per second."""
        self.questions.append((image, question))
        return self.answers.pop(0), 12, 30.0

    def memory_gb(self):
        return 1.0
