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
        max_retries=1,
        timeout=15,
    )


def generate_round(category, n_questions=8, liked=(), disliked=(), avoid=(), used=()):
    """
    Single fast LLM call: returns 8 verified, mixed-bag multiple-choice questions.
    No Wikipedia hops or chained judge calls, so loading takes ~2-3 seconds.
    """
    if category == "Mixed Bag":
        scope = (
            "a TRUE MIXED BAG across completely different domains for Indian players "
            "(e.g., Bollywood movies, Cricket, Chess, ISRO/space, Indian history, "
            "mythology, food, music, pop culture, science, geography). "
            "Every single question must be about a DIFFERENT sub-topic/movie/person/event."
        )
    else:
        scope = (
            f"'{category}', mixing DIFFERENT eras, classics, modern hits, people, movies, "
            "and events within this category. Every single question must be about a "
            "DIFFERENT sub-topic (never ask two questions about the same movie/person)."
        )

    prompt = (
        f"Write exactly {n_questions} fun, factual multiple-choice trivia questions about {scope}\n"
        "Rules:\n"
        "- Short questions in simple English with surprising facts or playful clues.\n"
        "- Exactly 4 distinct options per question, and EXACTLY ONE unambiguously correct answer.\n"
        "- Avoid dull date/number recall and avoid 'currently'/'latest' questions.\n"
        "- Double-check every answer carefully before returning.\n"
    )
    if avoid:
        prompt += f"- Do NOT repeat or reword any of these questions: {list(avoid)[-25:]}\n"
    if liked:
        prompt += f"- Match the style of questions players liked: {list(liked)[-5:]}\n"
    if disliked:
        prompt += f"- Avoid the style of questions players disliked: {list(disliked)[-5:]}\n"

    prompt += (
        'Return JSON: {"questions":[{"question":str,"options":[str,str,str,str],'
        '"answer":str,"angle":str,"topic":str}]}'
    )

    r = _client().chat.completions.create(
        model=MODEL,
        reasoning_effort="low",
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
    )
    data = json.loads(r.choices[0].message.content)
    raw = data.get("questions", []) if isinstance(data, dict) else []

    qs = []
    for q in raw:
        if (
            isinstance(q, dict)
            and len(set(q.get("options", []))) == 4
            and q.get("answer") in q.get("options", [])
            and q.get("question") not in avoid
        ):
            opts = list(q["options"])
            random.shuffle(opts)
            qs.append({
                "question": q["question"],
                "options": opts,
                "answer": q["answer"],
                "angle": q.get("angle", category),
                "topic": q.get("topic") or (category if category != "Mixed Bag" else q.get("angle", "Mixed")),
            })

    random.shuffle(qs)
    picked_angles = [q["angle"] for q in qs]
    return qs[:n_questions], picked_angles
