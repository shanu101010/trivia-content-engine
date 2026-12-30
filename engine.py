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
        timeout=45,
    )

def ask(prompt, key):
    r = _client().chat.completions.create(
        model=MODEL,
        reasoning_effort="low",
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
    )
    data = json.loads(r.choices[0].message.content)
    # The model may return {key: [...]}, [{key: [...]}] or a bare list
    if isinstance(data, list) and data and key in data[0]:
        data = data[0]
    return data[key] if isinstance(data, dict) else data

@lru_cache(maxsize=64)
def source(topic):
    r = requests.get(
        "https://en.wikipedia.org/w/api.php",
        timeout=20,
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

def discover_angles(category, n=4, used=()):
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

def generate(topic, n=5, version="v2", liked=(), disliked=(), avoid=()):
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
        p += f"Do not repeat or reword these: {list(avoid)[-30:]}\n"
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

def judge(topic, qs):
    """Independent check: the judge never sees the generator's answer key first."""
    if not qs:
        return []
    blind = [{"id": i, "question": q["question"], "options": q["options"]} for i, q in enumerate(qs)]
    src = source(topic)
    out = ask(
        "Answer each question using the SOURCE plus well-established knowledge. "
        "Flag it ambiguous if zero or several options fit, or you are unsure.\n"
        f"SOURCE:\n{src}\nQUESTIONS:\n{json.dumps(blind)}\n"
        'Return JSON: {"results":[{"id":int,"answer":str,"ambiguous":bool}]}',
        "results",
    )
    got = {r["id"]: r for r in out}
    return [
        i in got and not got[i]["ambiguous"] and got[i]["answer"] == q["answer"]
        for i, q in enumerate(qs)
    ]

def generate_round(category, n_angles=3, per_angle=2, liked=(), disliked=(), avoid=(), used=()):
    """
    Open-ended round generator:
    1. Discovers fresh sub-topics dynamically (no fixed list).
    2. Generates + judges them in parallel for speed.
    3. Interleaves results so back-to-back questions are never from the same angle.
    """
    picked = discover_angles(category, n=n_angles, used=used)

    def worker(angle):
        qs = generate(angle, n=per_angle, version="v2", liked=liked, disliked=disliked, avoid=avoid)
        if not qs:
            return []
        verdicts = judge(angle, qs)
        out = []
        for q, ok in zip(qs, verdicts):
            if ok:
                q["topic"] = category if category != "Mixed Bag" else angle
                q["angle"] = angle
                out.append(q)
        return out

    batch = []
    if picked:
        with ThreadPoolExecutor(max_workers=len(picked)) as ex:
            for res in ex.map(worker, picked):
                batch.extend(res)

    # Interleave by angle so consecutive questions are from different topics/movies
    by_angle = {}
    for q in batch:
        by_angle.setdefault(q["angle"], []).append(q)
    mixed = []
    while any(by_angle.values()):
        keys = list(by_angle.keys())
        random.shuffle(keys)
        for k in keys:
            if by_angle[k]:
                mixed.append(by_angle[k].pop(0))

    return mixed, picked
