import json, os, random, requests
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from openai import OpenAI

MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
BASE = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")

# Kept as category keys for compatibility with app.py; no hardcoded sub-topics.
ANGLES = {
    "Cricket": [],
    "Bollywood": [],
    "Chess": [],
    "Indian space programme": [],
}

FORMAT = (
    'Return JSON: {"questions":[{"question":str,"options":[4 strings],'
    '"answer":str (exactly one of the options),"evidence":str,"angle":str}]}'
)

def _client():
    return OpenAI(
        api_key=os.environ["GEMINI_API_KEY"],
        base_url=BASE,
        max_retries=1,
        timeout=20,
    )

def ask(prompt, key):
    r = _client().chat.completions.create(
        model=MODEL,
        reasoning_effort="low",
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
    )
    data = json.loads(r.choices[0].message.content)
    if isinstance(data, list) and data and key in data[0]:
        data = data[0]
    return data[key] if isinstance(data, dict) else data

@lru_cache(maxsize=64)
def source(topic):
    r = requests.get(
        "https://en.wikipedia.org/w/api.php",
        timeout=12,
        headers={"User-Agent": "trivia-engine/0.1 (student project)"},
        params={
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": topic,
            "gsrlimit": 1,
            "prop": "extracts",
            "explaintext": 1,
        },
    )
    r.raise_for_status()
    pages = r.json().get("query", {}).get("pages", {})
    if not pages:
        return ""
    return next(iter(pages.values())).get("extract", "")[:4000]

def discover_angles(category, n=3, used=()):
    """Dynamically brainstorm fresh, diverse Wikipedia-worthy sub-topics for any category."""
    if category == "Mixed Bag":
        prompt = (
            f"Give me {n} diverse, specific, fun trivia sub-topics for Indian players "
            "from DIFFERENT domains (e.g., Indian cinema, cricket, chess, ISRO/space, "
            "mythology, pop culture, history, food, music). "
            "Return exact Wikipedia article titles (e.g., 'RRR', 'Chandrayaan-3', 'Sholay', 'Viswanathan Anand'). "
        )
    else:
        prompt = (
            f"Give me {n} diverse, specific, well-known Wikipedia article titles related to '{category}' "
            "that Indian players would enjoy trivia about. Mix eras, classics, modern hits, people, and events. "
            "Never pick only one era or one franchise. "
        )
    if used:
        prompt += f"Do NOT repeat any of these: {list(used)[-40:]}\n"
    prompt += 'Return JSON: {"angles":[str]}'
    angles = ask(prompt, "angles")
    return [a for a in angles if isinstance(a, str) and a not in used][:n]

def generate(topic, n=3, version="v2", liked=(), disliked=(), avoid=()):
    """Generate grounded questions for a single angle/topic."""
    src = source(topic) if version == "v2" else ""
    if version == "v2" and not src:
        return []

    p = f"Write {n} fun multiple-choice trivia questions about '{topic}' for Indian players. "
    if version == "v2":
        p += (
            "Use ONLY facts in the SOURCE. Put the supporting sentence in evidence. "
            "Exactly one option may be correct. No 'currently' or 'latest' questions.\n"
            f"SOURCE:\n{src}\n"
        )
    p += (
        "Make them playful: surprising facts, little stories, 'guess who' clues. "
        "Short questions in simple English. Avoid dull date or number recall. "
        "Each question must test a different fact. "
        f'Set "angle" to "{topic}". '
    )
    if avoid:
        p += f"Do not repeat or reword these: {list(avoid)[-20:]}\n"
    if liked:
        p += f"Players liked questions like: {list(liked)[-5:]}\n"
    if disliked:
        p += f"Players disliked: {list(disliked)[-5:]}\n"

    qs = [
        q for q in ask(p + FORMAT, "questions")
        if len(set(q.get("options", []))) == 4
        and q.get("answer") in q.get("options", [])
        and q.get("question") not in avoid
    ]
    for q in qs:
        q.setdefault("angle", topic)
        random.shuffle(q["options"])
    return qs

def judge_batch(qs):
    """Single fast LLM call to judge all generated questions at once."""
    if not qs:
        return []
    blind = [
        {"id": i, "angle": q.get("angle", ""), "question": q["question"], "options": q["options"]}
        for i, q in enumerate(qs)
    ]
    out = ask(
        "Answer each trivia question using well-established knowledge. "
        "Flag it ambiguous if zero or several options fit, or you are unsure.\n"
        f"QUESTIONS:\n{json.dumps(blind)}\n"
        'Return JSON: {"results":[{"id":int,"answer":str,"ambiguous":bool}]}',
        "results",
    )
    got = {r["id"]: r for r in out}
    return [
        i in got and not got[i]["ambiguous"] and got[i]["answer"] == q["answer"]
        for i, q in enumerate(qs)
    ]

def judge(topic, qs):
    """Kept for backward compatibility with evaluate.py."""
    return judge_batch(qs)

def generate_round(category, n_angles=None, per_angle=3, liked=(), disliked=(), avoid=(), used=()):
    """
    Fast open-ended round generator:
    1. Discovers 2 (single topic) or 3 (Mixed Bag) fresh angles.
    2. Generates questions in parallel (single wave).
    3. Judges the entire combined batch in ONE single LLM call.
    4. Interleaves results so back-to-back questions are never from the same angle.
    """
    if n_angles is None:
        n_angles = 3 if category == "Mixed Bag" else 2

    picked = discover_angles(category, n=n_angles, used=used)
    if not picked:
        return [], []

    def worker(angle):
        try:
            qs = generate(angle, n=per_angle, version="v2", liked=liked, disliked=disliked, avoid=avoid)
            for q in qs:
                q["topic"] = category if category != "Mixed Bag" else angle
                q["angle"] = angle
            return qs
        except Exception:
            return []

    raw_batch = []
    with ThreadPoolExecutor(max_workers=len(picked)) as ex:
        for res in ex.map(worker, picked):
            raw_batch.extend(res)

    if not raw_batch:
        return [], picked

    verdicts = judge_batch(raw_batch)
    passed = [q for q, ok in zip(raw_batch, verdicts) if ok]

    # Interleave by angle so consecutive questions are from different topics/movies
    by_angle = {}
    for q in passed:
        by_angle.setdefault(q["angle"], []).append(q)
    mixed = []
    while any(by_angle.values()):
        keys = list(by_angle.keys())
        random.shuffle(keys)
        for k in keys:
            if by_angle[k]:
                mixed.append(by_angle[k].pop(0))

    return mixed, picked
