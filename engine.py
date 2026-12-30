import json
import os
import random
import re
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


def _candidate_models(api_key):
    """Fetch all generateContent models enabled for this key, newest Flash models first."""
    if _CACHED_MODEL:
        return [_CACHED_MODEL]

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

    def score(name):
        n = name.lower()
        s = 0
        if "flash" in n:
            s += 100
        if "lite" in n:
            s += 10
        if "3." in n or "3-" in n:
            s += 50
        elif "2.5" in n:
            s += 20
        if "preview" in n or "exp" in n:
            s -= 5
        return s

    return sorted(usable, key=score, reverse=True)


def _match_answer(ans, opts):
    """Match the answer even if the model adds extra spaces, casing, or 'A)' prefixes."""
    if ans in opts:
        return ans
    ans_low = ans.lower().strip()
    for o in opts:
        if o.lower().strip() == ans_low:
            return o
    # Handle single-letter answers like "A", "B", "C", "D"
    if len(ans_low) == 1 and ans_low in ("a", "b", "c", "d"):
        idx = ord(ans_low) - ord("a")
        if 0 <= idx < len(opts):
            return opts[idx]
    return None


def _parse_json(text):
    """Safely parse JSON even if wrapped in markdown code fences."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
    return json.loads(cleaned)


def generate_round(category, n_questions=8, liked=(), disliked=(), avoid=(), used=()):
    """Pulls live trivia questions directly from Gemini's native REST API."""
    global _CACHED_MODEL
    api_key = _get_api_key()
    models = _candidate_models(api_key)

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
        "- Exactly 4 DISTINCT options per question (no A/B/C/D prefixes inside the options).\n"
        "- Set 'answer' to the EXACT text of the one correct option.\n"
        "- No 'currently' or 'latest' questions.\n"
    )
    if avoid:
        prompt += f"- Do NOT repeat or reword these: {list(avoid)[-20:]}\n"
    if liked:
        prompt += f"- Match the style of questions players liked: {list(liked)[-5:]}\n"
    if disliked:
        prompt += f"- Avoid the style of questions players disliked: {list(disliked)[-5:]}\n"

    prompt += (
        'Return valid JSON only: {"questions":[{"question":str,"options":[str,str,str,str],'
        '"answer":str,"angle":str,"topic":str}]}'
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": 4096,
            "temperature": 0.7,
        },
    }

    r = None
    last_err = None
    for model_name in models:
        url = f"[https://generativelanguage.googleapis.com/v1beta/models/](https://generativelanguage.googleapis.com/v1beta/models/){model_name}:generateContent"
        resp = requests.post(url, params={"key": api_key}, json=payload, timeout=25)
        if resp.status_code == 200:
            _CACHED_MODEL = model_name
            r = resp
            break
        last_err = f"[model={model_name}] HTTP {resp.status_code}: {resp.text[:250]}"
        if resp.status_code == 404:
            continue
        raise RuntimeError(last_err)

    if r is None:
        raise RuntimeError(f"All models failed. Last error: {last_err}")

    body = r.json()
    candidates = body.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"Empty response from {_CACHED_MODEL}: {str(body)[:220]}")

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise RuntimeError(f"No text returned from {_CACHED_MODEL}.")

    data = _parse_json(text)
    if isinstance(data, list):
        raw = data
    elif isinstance(data, dict):
        raw = data.get("questions", [])
    else:
        raw = []

    qs = []
    for q in raw:
        if not isinstance(q, dict):
            continue
        q_text = str(q.get("question", "")).strip()
        raw_opts = q.get("options", [])
        if not q_text or not isinstance(raw_opts, list):
            continue
        opts = [str(o).strip() for o in raw_opts if str(o).strip()]
        # Deduplicate while preserving order
        seen_opts = []
        for o in opts:
            if o not in seen_opts:
                seen_opts.append(o)
        if len(seen_opts) != 4:
            continue
        ans = _match_answer(str(q.get("answer", "")).strip(), seen_opts)
        if not ans:
            continue
        random.shuffle(seen_opts)
        qs.append({
            "question": q_text,
            "options": seen_opts,
            "answer": ans,
            "angle": str(q.get("angle", category)),
            "topic": str(q.get("topic", category)),
        })

    if not qs:
        raise RuntimeError(f"[{_CACHED_MODEL}] Parsed 0 valid questions. Raw: {text[:220]}")

    random.shuffle(qs)
    return qs[:n_questions], [q["angle"] for q in qs]
