import json
import os
import random
from openai import OpenAI

MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
BASE = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")

ANGLES = {
    "Cricket": [],
    "Bollywood": [],
    "Chess": [],
    "Indian space programme": [],
}


def _client():
    return OpenAI(
        api_key=os.environ["GEMINI_API_KEY"],
        base_url=BASE,
        max_retries=0,   # prevents 30s double-wait on slow responses
        timeout=12,
    )


def generate_round(category, n_questions=8, liked=(), disliked=(), avoid=(), used=()):
    if category == "Mixed Bag":
        scope = (
            "a balanced MIXED BAG for Indian players containing EXACTLY: "
            "2 Cricket, 2 Bollywood, 2 Chess, and 2 Indian Space Programme (ISRO) questions."
        )
    else:
        scope = (
            f"'{category}', mixing DIFFERENT eras, classics, modern hits, famous players/people, "
            "and memorable events within this category."
        )

    prompt = (
        f"Write exactly {n_questions} short, fun, factual multiple-choice trivia questions about {scope}\n"
        "Rules:\n"
        "- Short question in simple English.\n"
        "- Exactly 4 DISTINCT options per question, and EXACTLY ONE unambiguously correct answer.\n"
        "- Set 'answer' to match one of the 4 options character-for-character.\n"
        "- No 'currently'/'latest' questions.\n"
    )
    if avoid:
        prompt += f"- Do NOT repeat these: {list(avoid)[-15:]}\n"

    prompt += (
        'Return JSON only: {"questions":[{"question":str,"options":[str,str,str,str],'
        '"answer":str,"angle":str,"topic":str}]}'
    )

    r = _client().chat.completions.create(
        model=MODEL,
        response_format={"type": "json_object"},
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}],
    )
    data = json.loads(r.choices[0].message.content)
    raw = data.get("questions", []) if isinstance(data, dict) else []

    qs = []
    for q in raw:
        opts = q.get("options", [])
        if (
            isinstance(q, dict)
            and len(opts) == 4
            and len(set(opts)) == 4
            and q.get("answer") in opts
        ):
            opts_copy = list(opts)
            random.shuffle(opts_copy)
            qs.append({
                "question": q["question"],
                "options": opts_copy,
                "answer": q["answer"],
                "angle": q.get("angle", category),
                "topic": q.get("topic", category),
            })

    random.shuffle(qs)
    return qs[:n_questions], [q["angle"] for q in qs]
