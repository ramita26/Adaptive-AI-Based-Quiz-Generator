from google import genai
import os

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


class HintAgent:

    @staticmethod
    def generate(question):

        prompt = f"""
You are an AI Hint Agent.

Generate ONE short hint for this multiple choice question.

Rules:
- Do NOT reveal the answer.
- Give only a clue.
- Maximum 25 words.
- Return only the hint.

Question:

{question}
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt
        )

        return response.text.strip()