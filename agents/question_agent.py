from agents.gemini_generator import generate_mcqs


class QuestionAgent:

    @staticmethod
    def generate(text):

        if not text:
            return []

        return generate_mcqs(
            text,
            num_questions=10
        )