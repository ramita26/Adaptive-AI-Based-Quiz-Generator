from google import genai
import os
import json

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


class RecommendationAgent:

    @staticmethod
    def generate(report):

        prompt = f"""
You are an AI Learning Recommendation Agent.

Analyze the student's quiz performance.

The report contains:
- Overall score
- Current difficulty level
- All attempted questions
- Topic of each question
- Whether each answer was correct

Identify:

1. Strong Areas
   - Topics answered correctly most often.

2. Needs Improvement
   - Topics answered incorrectly or frequently missed.

3. Recommendations
   - Practical suggestions on what to revise or practice.

Return ONLY valid JSON.

Example:

{{
    "strengths":[
        "DBMS",
        "SQL"
    ],

    "weaknesses":[
        "Deadlocks",
        "Normalization"
    ],

    "recommendations":[
        "Practice Deadlock problems.",
        "Revise Normal Forms."
    ]
}}

Student Report:

{json.dumps(report, indent=2)}
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt
        )

        text = (
            response.text
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

        return json.loads(text)