import json
import os
import random
from openai import OpenAI

MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash")
BASE = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")


def _client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise KeyError("GEMINI_API_KEY")
    return OpenAI(
        api_key=api_key,
        base_url=BASE,
        max_retries=1,
        timeout=20,
    )


def generate_round(category, n_questions=8, liked=(), disliked=(), avoid=(), used=()):
    """Pulls live trivia questions directly from the Gemini API."""
    if category == "Mixed Bag":
        scope = (
            "a balanced MIXED BAG for Indian players containing EXACTLY: "
            "2 Cricket, 2 Bollywood, 2 Chess, and 2 Indian Space Programme (ISRO) questions."
        )
    else:
        scope = (
            f"'{category}', mixing different eras, classics, modern hits, famous players/people, "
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
        prompt += f"- Do NOT repeat or reword these: {list(avoid)[-20:]}\n"
    if liked:
        prompt += f"- Match the style of questions players liked: {list(liked)[-5:]}\n"
    if disliked:
        prompt += f"- Avoid the style of questions players disliked: {list(disliked)[-5:]}\n"

    prompt += (
        'Return JSON only: {"questions":[{"question":str,"options":[str,str,str,str],'
        '"answer":str,"angle":str,"topic":str}]}'
    )

    try:
        r = _client().chat.completions.create(
            model=MODEL,
            response_format={"type": "json_object"},
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:
        raise RuntimeError(f"[model={MODEL}, base={BASE}] {e}") from e

    data = json.loads(r.choices[0].message.content)
    raw = data.get("questions", []) if isinstance(data, dict) else []

    qs = []
    for q in raw:
        if not isinstance(q, dict):
            continue
        opts = [str(o).strip() for o in q.get("options", [])]
        ans = str(q.get("answer", "")).strip()
        if len(opts) == 4 and len(set(opts)) == 4 and ans in opts:
            random.shuffle(opts)
            qs.append({
                "question": str(q["question"]).strip(),
                "options": opts,
                "answer": ans,
                "angle": q.get("angle", category),
                "topic": q.get("topic", category),
            })

    random.shuffle(qs)
    return qs[:n_questions], [q["angle"] for q in qs]
