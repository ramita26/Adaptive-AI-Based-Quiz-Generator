from google import genai
import os
import json
import random
import re


# ============================================================
# GEMINI CLIENT
# ============================================================

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL_NAME = "gemini-3.5-flash"


# ============================================================
# JSON CLEANING
# ============================================================

def clean_json(text):

    if not text:
        return ""

    text = str(text).strip()

    text = text.replace("```json", "")
    text = text.replace("```", "")

    text = text.strip()

    start = text.find("[")
    end = text.rfind("]")

    if start != -1 and end != -1:
        text = text[start:end + 1]

    return text


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text):

    text = str(text or "")

    text = text.replace("\x00", " ")

    text = re.sub(r"[ \t]+", " ", text)

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def normalize_inline(text):

    return re.sub(
        r"\s+",
        " ",
        str(text or "").strip()
    )


# ============================================================
# MCQ VALIDATION
# ============================================================

def validate_mcq(mcq):

    required = [
        "topic",
        "question",
        "option_a",
        "option_b",
        "option_c",
        "option_d",
        "correct_option",
        "difficulty",
        "difficulty_confidence",
        "difficulty_reason",
        "explanation"
    ]

    if not isinstance(mcq, dict):
        return False

    # Check required fields
    for key in required:

        if key not in mcq:
            return False

        if not str(mcq[key]).strip():
            return False

    question = normalize_inline(
        mcq["question"]
    )

    options = [
        normalize_inline(mcq["option_a"]),
        normalize_inline(mcq["option_b"]),
        normalize_inline(mcq["option_c"]),
        normalize_inline(mcq["option_d"])
    ]

    correct = str(
        mcq["correct_option"]
    ).strip().upper()

    # --------------------------------------------------------
    # Correct option
    # --------------------------------------------------------

    if correct not in ["A", "B", "C", "D"]:
        return False

    # --------------------------------------------------------
    # Question length
    # --------------------------------------------------------

    if len(question.split()) < 6:
        return False

    if len(question.split()) > 45:
        return False

    # --------------------------------------------------------
    # Question should be an actual question
    # --------------------------------------------------------

    if not question.endswith("?"):
        return False

    # --------------------------------------------------------
    # Reject generic questions
    # --------------------------------------------------------

    bad_question_starts = [
        "what is language",
        "what is system",
        "what is message",
        "what is key",
        "what is thing",
        "what is this"
    ]

    q_lower = question.lower()

    for bad in bad_question_starts:

        if q_lower.startswith(bad):
            return False

    generic_questions = {
        "what is the concept?",
        "what is this concept?",
        "which is correct?",
        "which statement is correct?"
    }

    if q_lower in generic_questions:
        return False

    # --------------------------------------------------------
    # Options must be different
    # --------------------------------------------------------

    if len(
        set(option.lower() for option in options)
    ) != 4:

        return False

    # --------------------------------------------------------
    # Bad option patterns
    # --------------------------------------------------------

    forbidden = [
        "none of the above",
        "all of the above",
        "all of these",
        "both a and b",
        "both a & b",
        "cannot be determined",
        "not given"
    ]

    for option in options:

        low = option.lower()

        for bad in forbidden:

            if bad in low:
                return False

        if len(option.split()) == 0:
            return False

        if len(option.split()) > 35:
            return False

    # --------------------------------------------------------
    # Normalize fields
    # --------------------------------------------------------

    mcq["topic"] = normalize_inline(
        mcq["topic"]
    )

    mcq["question"] = question

    mcq["option_a"] = options[0]
    mcq["option_b"] = options[1]
    mcq["option_c"] = options[2]
    mcq["option_d"] = options[3]

    mcq["correct_option"] = correct

    mcq["difficulty"] = str(
        mcq["difficulty"]
    ).strip().lower()

    if mcq["difficulty"] not in [
        "easy",
        "medium",
        "hard"
    ]:
        return False

    # --------------------------------------------------------
    # Difficulty confidence
    # --------------------------------------------------------

    try:

        mcq["difficulty_confidence"] = max(
            0,
            min(
                100,
                int(mcq["difficulty_confidence"])
            )
        )

    except (TypeError, ValueError):

        mcq["difficulty_confidence"] = 85

    mcq["difficulty_reason"] = normalize_inline(
        mcq["difficulty_reason"]
    )

    mcq["explanation"] = normalize_inline(
        mcq["explanation"]
    )

    if len(
        mcq["explanation"].split()
    ) > 80:

        return False

    return True


# ============================================================
# REMOVE DUPLICATES
# ============================================================

def remove_duplicates(mcqs):

    final = []

    seen_questions = set()

    for mcq in mcqs:

        question = normalize_inline(
            mcq["question"]
        ).lower()

        key = re.sub(
            r"[^a-z0-9 ]",
            "",
            question
        )

        if key in seen_questions:
            continue

        seen_questions.add(key)

        final.append(mcq)

    return final


# ============================================================
# DOCUMENT CHUNKING
# ============================================================

def split_into_chunks(
    text,
    max_words=1400
):

    text = normalize_text(text)

    paragraphs = [
        normalize_inline(p)
        for p in re.split(
            r"\n\s*\n",
            text
        )
        if normalize_inline(p)
    ]

    if not paragraphs:
        return []

    chunks = []

    current = []

    current_words = 0

    for paragraph in paragraphs:

        paragraph_words = len(
            paragraph.split()
        )

        # Very large paragraph
        if paragraph_words > max_words:

            words = paragraph.split()

            for i in range(
                0,
                len(words),
                max_words
            ):

                part = " ".join(
                    words[
                        i:i + max_words
                    ]
                )

                if current:

                    chunks.append(
                        " ".join(current)
                    )

                    current = []
                    current_words = 0

                chunks.append(part)

            continue

        # Start a new chunk
        if (
            current_words + paragraph_words
            > max_words
            and current
        ):

            chunks.append(
                " ".join(current)
            )

            current = []
            current_words = 0

        current.append(paragraph)

        current_words += paragraph_words

    if current:

        chunks.append(
            " ".join(current)
        )

    return chunks


# ============================================================
# QUESTION DISTRIBUTION
# ============================================================

def allocate_questions(
    total,
    chunk_count
):

    if chunk_count <= 0:
        return []

    total = max(
        1,
        int(total)
    )

    base = total // chunk_count

    remainder = total % chunk_count

    result = []

    for i in range(chunk_count):

        count = base

        if i < remainder:
            count += 1

        result.append(count)

    return result


# ============================================================
# GENERATION PROMPT
# ============================================================

def build_generation_prompt(
    chunk,
    count
):

    if count <= 0:
        return ""

    if count == 1:

        type_plan = (
            "1 important concept/application question"
        )

    elif count == 2:

        type_plan = (
            "1 concept/definition question "
            "and 1 application or comparison question"
        )

    elif count == 3:

        type_plan = (
            "1 definition/concept, "
            "1 application, "
            "1 comparison/scenario"
        )

    elif count == 4:

        type_plan = (
            "1 definition, "
            "1 purpose, "
            "1 application, "
            "1 comparison/scenario"
        )

    else:

        type_plan = (
            "approximately 25% definition/concept, "
            "25% purpose or interpretation, "
            "25% application/scenario, "
            "25% comparison/analysis"
        )

    prompt = f"""

You are an expert university professor,
technical interviewer and placement-question designer.

You are generating MCQs from the supplied study material.

Your PRIMARY goal is HIGH QUESTION QUALITY.

Do NOT generate questions just to reach the required number.

============================================================
SOURCE MATERIAL
============================================================

{chunk}

============================================================

Generate EXACTLY {count} high-quality MCQs.

============================================================
QUESTION DESIGN
============================================================

Use this approximate question-type distribution:

{type_plan}

Every question MUST:

1. Test an important concept from the source material.

2. Be understandable without seeing the source paragraph.

3. Have exactly ONE unambiguously correct answer.

4. Test understanding rather than merely copying a sentence.

5. Use correct technical terminology.

6. Avoid trivial questions.

7. Avoid repeatedly asking the same concept.

8. Avoid questions about:
   - page numbers
   - headings
   - formatting
   - captions
   - insignificant examples
   - document structure

9. Application questions should contain a realistic situation.

10. Scenario questions must require reasoning using the
    concepts in the study material.

11. Comparison questions must compare concepts that actually
    appear in the study material.

12. Do not invent facts that contradict the source.

============================================================
OPTION QUALITY — VERY IMPORTANT
============================================================

Every question must have EXACTLY FOUR options.

The options are just as important as the question.

For every question:

- All four options must belong to the SAME topic.
- All four options must be technically meaningful.
- Wrong options must be plausible.
- Wrong options should represent realistic student mistakes.
- Wrong options must NOT be random concepts.
- Wrong options must NOT be obviously absurd.
- Options should have approximately similar length.
- Options should have similar grammatical structure.
- Do not make the correct answer obviously longer.
- Do not make the correct answer obviously more detailed.
- Do not repeat the same option using different wording.
- Only ONE option may be correct.

NEVER use:

- All of the above
- None of the above
- Both A and B
- All of these
- Cannot be determined
- Not given

============================================================
DISTRACTOR GENERATION
============================================================

Create distractors using realistic misunderstandings.

For example:

If the correct concept is:

"TCP provides reliable, connection-oriented communication."

Bad distractors:

"HTML creates web pages."
"RAM stores temporary data."
"Python is a programming language."

These are unrelated and must NOT be used.

Better distractors would be concepts closely related to:

- TCP
- UDP
- reliability
- connection establishment
- transport-layer behavior

The student should need actual knowledge to distinguish
the correct option.

============================================================
SOURCE GROUNDING
============================================================

Every answer must be supported by the source material.

Do not invent:

- definitions
- numerical values
- technical properties
- advantages
- disadvantages
- relationships
- protocols
- algorithms

unless they are clearly supported by the source.

If a section does not contain enough information for a good MCQ,
choose another important concept instead.

============================================================
DIFFICULTY
============================================================

EASY:

- basic concept
- definition
- recognition
- fundamental understanding

MEDIUM:

- purpose
- distinction
- interpretation
- straightforward application

HARD:

- scenario
- analysis
- multi-step reasoning
- comparison
- problem solving

Do NOT make a question hard simply by making the wording longer.

============================================================
QUALITY REVIEW
============================================================

Before returning the JSON, silently review EVERY question.

Reject or rewrite a question if:

- the question is vague
- grammar is poor
- more than one option could be correct
- no option is clearly correct
- distractors are unrelated
- distractors are obviously wrong
- the correct option is much longer than the others
- the question is trivial
- the question repeats another question
- the answer is not supported by the source
- the question tests insignificant information

Only return questions that pass ALL checks.

============================================================
OUTPUT
============================================================

Return ONLY valid JSON.

Return EXACTLY {count} objects.

Format:

[
  {{
    "topic": "short meaningful topic",
    "question": "complete question?",
    "option_a": "plausible option",
    "option_b": "plausible option",
    "option_c": "plausible option",
    "option_d": "plausible option",
    "correct_option": "A",
    "difficulty": "easy",
    "difficulty_confidence": 90,
    "difficulty_reason": "Short reason.",
    "explanation": "Explain why the answer is correct and briefly distinguish it from the distractors."
  }}
]

Do NOT return markdown.

Do NOT return commentary.

"""

    return prompt


# ============================================================
# SECOND AI REVIEW
# ============================================================

def review_mcqs(
    chunk,
    mcqs
):

    if not mcqs:
        return []

    compact = json.dumps(
        mcqs,
        ensure_ascii=False
    )

    prompt = f"""

You are a STRICT university examination question reviewer.

Review the following generated MCQs against the source material.

============================================================
SOURCE MATERIAL
============================================================

{chunk}

============================================================
GENERATED MCQs
============================================================

{compact}

============================================================
YOUR TASK
============================================================

Review EVERY question.

For each question:

1. Verify that the question tests an important concept.

2. Verify that the answer is supported by the source.

3. Verify that EXACTLY ONE option is correct.

4. Verify that the three distractors are plausible.

5. Verify that every distractor belongs to the same topic.

6. Remove random or unrelated options.

7. Remove obviously absurd distractors.

8. Make distractors realistic student mistakes.

9. Make option lengths reasonably similar.

10. Fix grammar.

11. Remove trivial questions.

12. Remove duplicate questions.

13. If the question is weak, REWRITE it.

14. If the options are weak, REPLACE them.

15. Preserve the original concept whenever possible.

16. Do not introduce unsupported facts.

17. Never use:
    - All of the above
    - None of the above
    - Both A and B
    - All of these

============================================================
FINAL REQUIREMENTS
============================================================

Every returned question must have:

- one correct answer
- three plausible distractors
- technically meaningful options
- good grammar
- source grounding
- appropriate difficulty

Return ONLY the improved JSON array.

Use exactly these fields:

topic
question
option_a
option_b
option_c
option_d
correct_option
difficulty
difficulty_confidence
difficulty_reason
explanation

"""

    try:

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        raw = clean_json(
            getattr(
                response,
                "text",
                ""
            )
        )

        if not raw:
            return mcqs

        reviewed = json.loads(raw)

        if not isinstance(
            reviewed,
            list
        ):
            return mcqs

        valid = []

        for item in reviewed:

            if validate_mcq(item):

                valid.append(item)

        return valid

    except Exception as e:

        print(
            "MCQ review failed:",
            e
        )

        return mcqs


# ============================================================
# MAIN GENERATOR
# ============================================================

def generate_mcqs(
    text,
    num_questions=10
):

    text = normalize_text(text)

    if not text:
        return []

    chunks = split_into_chunks(
        text
    )

    if not chunks:
        return []

    allocations = allocate_questions(
        num_questions,
        len(chunks)
    )

    all_mcqs = []

    for index, (
        chunk,
        count
    ) in enumerate(
        zip(
            chunks,
            allocations
        ),
        start=1
    ):

        if count <= 0:
            continue

        prompt = build_generation_prompt(
            chunk,
            count
        )

        generated = []

        # ----------------------------------------------------
        # Generation attempt
        # ----------------------------------------------------

        for attempt in range(2):

            try:

                response = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=prompt
                )

                raw = clean_json(
                    getattr(
                        response,
                        "text",
                        ""
                    )
                )

                if not raw:
                    continue

                data = json.loads(raw)

                if not isinstance(
                    data,
                    list
                ):
                    continue

                generated = []

                for mcq in data:

                    if validate_mcq(mcq):

                        generated.append(mcq)

                generated = remove_duplicates(
                    generated
                )

                if generated:
                    break

            except Exception as e:

                print(
                    f"Generation failed "
                    f"for chunk {index}, "
                    f"attempt {attempt + 1}:",
                    e
                )

        # ----------------------------------------------------
        # AI review
        # ----------------------------------------------------

        if generated:

            reviewed = review_mcqs(
                chunk,
                generated
            )

            if reviewed:

                generated = reviewed

        all_mcqs.extend(
            generated
        )

    # ========================================================
    # GLOBAL CLEANUP
    # ========================================================

    all_mcqs = remove_duplicates(
        all_mcqs
    )

    final = []

    for mcq in all_mcqs:

        if validate_mcq(mcq):

            final.append(mcq)

    # ========================================================
    # FINAL LIMIT
    # ========================================================

    if len(final) > num_questions:

        random.shuffle(final)

        final = final[
            :num_questions
        ]

    print("=" * 70)
    print(
        "TOTAL HIGH-QUALITY MCQs:",
        len(final)
    )
    print("=" * 70)

    return final