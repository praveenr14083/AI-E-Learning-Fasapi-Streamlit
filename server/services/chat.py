from models.chat import Chat
from lib.groq import groq_api
import json
import logging

logger = logging.getLogger(__name__)


def learning_material_prompt(topic: str) -> str:
    return f"""
You are an expert instructor and curriculum designer.

Generate a COMPLETE and DETAILED SYLLABUS for the topic:
"{topic}"

Target length:
- Around 1000 words (not less than 900, not more than 1100)

Structure the syllabus clearly using numbered headings and subtopics.

Required Syllabus Structure:

1. Introduction to the Topic
   - What the topic is
   - Why it is important
   - Where it is used

2. Prerequisites
   - Required background knowledge
   - Tools or technologies needed

3. Core Fundamentals
   - Basic concepts
   - Terminologies
   - Core principles

4. Intermediate Concepts
   - Key components
   - Internal working
   - Common patterns or methods

5. Advanced Concepts
   - Complex topics
   - Optimization techniques
   - Best practices

6. Practical Implementation
   - Step-by-step workflow
   - Common use cases
   - Hands-on examples (conceptual, no code unless necessary)

7. Tools and Ecosystem
   - Related libraries, frameworks, or tools
   - Industry-standard practices

8. Common Mistakes and Pitfalls
   - Beginner mistakes
   - Performance or design issues

9. Real-World Applications
   - Industry use cases
   - Case-study-style explanations

10. Career and Learning Path
    - Roles that use this topic
    - How it fits into a professional roadmap

11. Summary and Key Takeaways
    - Bullet-point recap of the entire syllabus

Rules:
- Use clear headings
- Use bullet points wherever possible
- Each section must be well-detailed (not shallow)
- Avoid long paragraphs (max 3–4 lines)
- No unnecessary filler content
- Output must be plain text (no markdown, no code blocks)
"""


def practice_questions_prompt(topic: str) -> str:
    return f"""
You are an API.

Return ONLY valid JSON.
No markdown.
No extra text.

Format:

{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{
        "A": "Option A",
        "B": "Option B",
        "C": "Option C",
        "D": "Option D"
      }},
      "answer": "A",
      "explanation": "Short explanation"
    }}
  ]
}}

Create EXACTLY 5 MCQs on:
{topic}
"""


def generate_learning_material(topic: str):
    system_prompt = learning_material_prompt(topic)
    return groq_api(user_prompt=topic, system_prompt=system_prompt)


def _find_json_substring(text: str):
    """Find the first balanced JSON object substring in text or return None."""
    start = text.find("{")
    if start == -1:
        return None
    stack = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            stack += 1
        elif text[i] == "}":
            stack -= 1
            if stack == 0:
                return text[start : i + 1]
    return None


def generate_practice_questions(topic: str):
    system_prompt = practice_questions_prompt(topic)
    response = groq_api(user_prompt=topic, system_prompt=system_prompt)
    resp = response.strip() if isinstance(response, str) else str(response)

    # Log a truncated snippet for debugging
    logger.debug("MCQ model response (snippet): %s", resp[:2000])

    # 1) Try direct JSON parse
    try:
        return json.loads(resp)
    except json.JSONDecodeError:
        pass

    import re

    # 2) Try extracting JSON from fenced code blocks ```...```
    code_blocks = re.findall(r"```(?:json)?\s*(.*?)```", resp, flags=re.S | re.I)
    for cb in code_blocks:
        try:
            return json.loads(cb.strip())
        except json.JSONDecodeError:
            continue

    # 3) Try extracting the "questions": [...] portion and wrap in an object
    m = re.search(r'("questions"\s*:\s*\[.*\])', resp, flags=re.S | re.I)
    if m:
        candidate = "{" + m.group(1) + "}"
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    # 4) Try finding the first balanced JSON object
    sub = _find_json_substring(resp)
    if sub:
        try:
            return json.loads(sub)
        except json.JSONDecodeError:
            pass

    # 5) Heuristic fixes: normalize smart quotes, convert single to double quotes, remove trailing commas
    resp_fixed = (
        resp.replace("“", '"')
        .replace("”", '"')
        .replace("‘", "'")
        .replace("’", "'")
        .replace("—", "-")
    )
    # remove trailing commas before } or ]
    resp_fixed = re.sub(r",\s*([}\]])", r"\1", resp_fixed)
    # convert single quotes to double quotes if it looks like JSON with single quotes
    if "'" in resp_fixed and '"' not in resp_fixed:
        resp_fixed = resp_fixed.replace("'", '"')

    try:
        return json.loads(resp_fixed)
    except json.JSONDecodeError:
        pass

    # If all attempts fail, log longer snippet and raise with detail for the route to include in the response
    logger.error("Failed to parse MCQ JSON. Full response snippet: %s", resp[:4000])
    raise ValueError(
        f"Model did not return valid JSON for MCQs. Response snippet: {resp[:1000]}"
    )


def ask_question(req_question: str, db):
    system_prompt = "You are a helpful assistant for answering questions."
    answer = groq_api(user_prompt=req_question, system_prompt=system_prompt)
    chat = Chat(question=req_question, answer=answer)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def get_chat_history(db):
    return db.query(Chat).order_by(Chat.timestamp.desc()).all()
