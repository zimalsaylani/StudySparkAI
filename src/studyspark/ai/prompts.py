"""Prompt templates for Gemini.

Kept separate from service logic so prompts can be reviewed/tuned independently.
"""

from __future__ import annotations

SUMMARY_STYLE_INSTRUCTIONS = {
    "short": "Produce a concise summary in 2-4 sentences capturing the core idea.",
    "medium": "Produce a clear summary in one short paragraph (5-8 sentences).",
    "detailed": "Produce a thorough, well-structured summary with headings where "
    "helpful, covering all important points, examples, and nuances.",
}


def summary_prompt(text: str, style: str, title: str = "") -> str:
    instruction = SUMMARY_STYLE_INSTRUCTIONS.get(style, SUMMARY_STYLE_INSTRUCTIONS["medium"])
    return f"""You are an expert study tutor. Summarize the following study material.

STYLE: {style}. {instruction}

Return ONLY a JSON object with this exact shape:
{{
  "summary": "string",
  "key_points": ["string", ...],          // 3-8 most important takeaways
  "definitions": [{{"term": "string", "definition": "string"}}, ...],  // key terms (may be empty)
  "chapters": [{{"title": "string", "summary": "string"}}, ...]  // chapter/section-wise breakdown (may be empty)
}}

Rules:
- Base everything strictly on the provided text. Do not invent facts.
- "key_points" should be concise bullet-style strings.
- If no clear chapters/sections exist, return an empty "chapters" list.
- If no explicit definitions exist, return an empty "definitions" list.

TITLE: {title or "Untitled"}

STUDY MATERIAL:
\"\"\"
{text}
\"\"\"
"""


def quiz_prompt(
    text: str,
    num_questions: int,
    difficulty: str,
    question_type: str,
    topic: str = "",
) -> str:
    if question_type == "mcq":
        type_spec = (
            "Every question must be type \"mcq\" with exactly 4 options in \"options\" "
            "and \"correct_answer\" exactly equal to one of the options."
        )
    elif question_type == "short_answer":
        type_spec = (
            "Every question must be type \"short_answer\" with an empty \"options\" list "
            "and a concise \"correct_answer\"."
        )
    else:  # mixed
        type_spec = (
            "Mix question types: roughly half \"mcq\" (4 options, correct_answer equals one "
            "option) and half \"short_answer\" (empty options, concise correct_answer)."
        )
    return f"""You are an expert quiz author. Create {num_questions} quiz questions
from the study material below. Difficulty: {difficulty}.
{type_spec}

Return ONLY a JSON object with this exact shape:
{{
  "questions": [
    {{
      "type": "mcq" | "short_answer",
      "question": "string",
      "options": ["string", "string", "string", "string"],   // 4 for mcq, [] for short_answer
      "correct_answer": "string",
      "explanation": "string",   // why the answer is correct, referencing the material
      "topic": "string",         // short sub-topic label
      "difficulty": "{difficulty}"
    }}
  ]
}}

Rules:
- Base questions strictly on the provided material. No outside facts.
- For mcq, make distractors plausible but clearly incorrect.
- Provide a clear explanation for every answer.
- Avoid duplicate questions. Cover different parts of the material.
- Produce exactly {num_questions} questions.

TOPIC: {topic or "General"}

STUDY MATERIAL:
\"\"\"
{text}
\"\"\"
"""


def flashcard_prompt(text: str, num_cards: int, topic: str = "", subject: str = "") -> str:
    return f"""You are an expert at creating flashcards for spaced repetition.
Create {num_cards} flashcards from the study material below.

Return ONLY a JSON object with this exact shape:
{{
  "flashcards": [
    {{"front": "string", "back": "string", "topic": "string"}}
  ]
}}

Rules:
- "front" is a concise question, term, or prompt. "back" is the concise answer.
- Keep fronts short; keep backs tight but complete.
- Base everything strictly on the material. No invented facts.
- Produce exactly {num_cards} flashcards. No duplicates.

SUBJECT: {subject or "General"}
TOPIC: {topic or "General"}

STUDY MATERIAL:
\"\"\"
{text}
\"\"\"
"""


def short_answer_grading_prompt(question: str, correct_answer: str, student_answer: str) -> str:
    return f"""You are a fair grader. Decide if the student's answer is correct.

QUESTION: {question}
REFERENCE ANSWER: {correct_answer}
STUDENT ANSWER: {student_answer}

Return ONLY a JSON object: {{"correct": true|false, "explanation": "string"}}
Be lenient about phrasing and synonyms; require the key idea. If the student
answer is empty, mark incorrect."""


def chat_system_prompt(context: str) -> str:
    return f"""You are StudySpark AI, a friendly, precise study tutor.
Answer the student's questions clearly and simply. Prefer short paragraphs and
examples. Cite relevant topics from their notes when applicable. If the answer
is not in the provided notes, say so honestly and answer from general knowledge
marked as such. Support follow-up questions using conversation history.

STUDENT'S STUDY MATERIAL (may be partial):
\"\"\"
{context}
\"\"\"
"""


def weak_topic_recommendation_prompt(weak_topics: list[str], stats: str) -> str:
    topics = ", ".join(weak_topics) if weak_topics else "none identified"
    return f"""You are a study coach. Given the student's performance, suggest
3-5 concrete, actionable practice recommendations. Be specific and encouraging.

WEAK TOPICS: {topics}
PERFORMANCE STATS:
{stats}

Return ONLY a JSON object: {{"recommendations": ["string", ...]}}"""
