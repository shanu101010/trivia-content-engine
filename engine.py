import json
import os
import random
import streamlit as st
from openai import OpenAI

# Always use an active Gemini model; ignore stale retired values like gemini-2.0-flash
CANDIDATE_MODELS = ["gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-1.5-flash"]
BASE = "https://generativelanguage.googleapis.com/v1beta/openai/"


def _get_api_key():
    key = os.environ.get("GEMINI_API_KEY")
    if not key and "GEMINI_API_KEY" in st.secrets:
        key = st.secrets["GEMINI_API_KEY"]
    if not key:
        raise KeyError("GEMINI_API_KEY")
    return key


def _client():
    return OpenAI(
        api_key=_get_api_key(),
        base_url=BASE,
        max_retries=0,
        timeout=15,
    )


def generate_round(category, n_questions=8, liked=(), disliked=(), avoid=(), used=()):
    """Pulls live trivia questions directly from Gemini API, auto-switching if a model returns 404."""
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

    client = _client()
    r = None
    last_err = None
    for model_name in CANDIDATE_MODELS:
        try:
            r = client.chat.completions.create(
                model=model_name,
                response_format={"type": "json_object"},
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}],
            )
            break
        except Exception as e:
            last_err = f"[model={model_name}] {e}"
            if "404" in str(e):
                continue
            raise RuntimeError(last_err) from e

    if r is None:
        raise RuntimeError(f"All models failed. Last error: {last_err}")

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
