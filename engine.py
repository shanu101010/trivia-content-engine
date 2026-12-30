import json
import os
import random
import requests
import streamlit as st

_CACHED_MODEL = None


def _get_api_key():
    key = os.environ.get("GEMINI_API_KEY")
    if not key and "GEMINI_API_KEY" in st.secrets:
        key = st.secrets["GEMINI_API_KEY"]
    if not key:
        raise KeyError("GEMINI_API_KEY")
    return key.strip()


def _pick_working_model(api_key):
    """Query Google's models endpoint once to pick an active generateContent model."""
    global _CACHED_MODEL
    if _CACHED_MODEL:
        return _CACHED_MODEL

    r = requests.get(
        "https://generativelanguage.googleapis.com/v1beta/models",
        params={"key": api_key},
        timeout=10,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Could not list models ({r.status_code}): {r.text[:250]}")

    models = r.json().get("models", [])
    usable = [
        m["name"].replace("models/", "")
        for m in models
        if "generateContent" in m.get("supportedGenerationMethods", [])
    ]
    if not usable:
        raise RuntimeError("No generateContent models enabled for this API key.")

    # Prefer fast Flash models in order
    for preferred in ("gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"):
        if preferred in usable:
            _CACHED_MODEL = preferred
            return _CACHED_MODEL

    # Otherwise pick the first flash model available, or the first usable model
    flash = [m for m in usable if "flash" in m.lower()]
    _CACHED_MODEL = flash[0] if flash else usable[0]
    return _CACHED_MODEL


def generate_round(category, n_questions=8, liked=(), disliked=(), avoid=(), used=()):
    """Pulls live trivia questions directly from Gemini's native REST API."""
    api_key = _get_api_key()
    model_name = _pick_working_model(api_key)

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

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": 1500,
        },
    }

    r = requests.post(url, params={"key": api_key}, json=payload, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"[model={model_name}] HTTP {r.status_code}: {r.text[:250]}")

    body = r.json()
    text = body["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(text)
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
