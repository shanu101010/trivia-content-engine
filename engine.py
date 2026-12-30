import json, os, random, requests
from functools import lru_cache
from openai import OpenAI

MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
BASE = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")

def ask(prompt, key):
    client = OpenAI(api_key=os.environ["GEMINI_API_KEY"], base_url=BASE,
                    max_retries=1, timeout=45)
    r = client.chat.completions.create(
        model=MODEL, reasoning_effort="low",
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}])
    data = json.loads(r.choices[0].message.content)
    # The model may return {key: [...]}, [{key: [...]}] or a bare list
    if isinstance(data, list) and data and key in data[0]:
        data = data[0]
    return data[key] if isinstance(data, dict) else data

@lru_cache(maxsize=32)
def source(topic):
    r = requests.get("https://en.wikipedia.org/w/api.php", timeout=20,
        headers={"User-Agent": "trivia-engine/0.1 (student project)"},
        params={"action": "query", "format": "json", "generator": "search",
                "gsrsearch": topic, "gsrlimit": 1, "prop": "extracts", "explaintext": 1})
    r.raise_for_status()
    return next(iter(r.json()["query"]["pages"].values()))["extract"][:4000]

FORMAT = ('Return JSON: {"questions":[{"question":str,"options":[4 strings],'
          '"answer":str (exactly one of the options),"evidence":str}]}')

ANGLES = {
    "Cricket": ["Cricket World Cup", "Indian Premier League", "Sachin Tendulkar", "MS Dhoni", "Virat Kohli", "Kapil Dev", "Mithali Raj"],
    "Bollywood": ["Sholay", "Lagaan", "Shah Rukh Khan", "Dilwale Dulhania Le Jayenge", "3 Idiots", "A. R. Rahman", "Amitabh Bachchan"],
    "Chess": ["Chess", "Viswanathan Anand", "Magnus Carlsen", "Gukesh Dommaraju", "Chaturanga", "World Chess Championship"],
    "Indian space programme": ["Chandrayaan-3", "Mars Orbiter Mission", "ISRO", "Rakesh Sharma", "Aditya-L1", "Aryabhata satellite"],
}

def generate(topic, n=5, version="v2", liked=(), disliked=(), avoid=()):
    p = f"Write {n} fun multiple-choice trivia questions about {topic} for Indian players. "
    if version == "v2":
        p += ("Use ONLY facts in the SOURCE. Put the supporting sentence in evidence. "
              "Exactly one option may be correct. No 'currently' or 'latest' questions.\n"
              f"SOURCE:\n{source(topic)}\n")
    p += ("Make them playful: surprising facts, little stories, 'guess who' clues. "
          "Short questions in simple English. Avoid dull date or number recall. "
          "Each question must test a different fact. ")
    if avoid: p += f"Do not repeat or reword these: {list(avoid)[-30:]}\n"
    if liked: p += f"Players liked questions like: {list(liked)[-5:]}\n"
    if disliked: p += f"Players disliked: {list(disliked)[-5:]}\n"
    qs = [q for q in ask(p + FORMAT, "questions")
          if len(set(q["options"])) == 4 and q["answer"] in q["options"]
          and q["question"] not in avoid]
    for q in qs:
        random.shuffle(q["options"])
    return qs

def generate_mixed(angle, n=2, liked=(), disliked=(), avoid=()):
    return generate(angle, n=n, version="v2", liked=liked, disliked=disliked, avoid=avoid)

def judge(topic, qs):
    """Independent check: the judge never sees the generator's answer key first."""
    blind = [{"id": i, "question": q["question"], "options": q["options"]} for i, q in enumerate(qs)]
    out = ask("Answer each question using the SOURCE plus well-established knowledge. "
        "Flag it ambiguous if zero or several options fit, or you are unsure.\n"
        f"SOURCE:\n{source(topic)}\nQUESTIONS:\n{json.dumps(blind)}\n"
        'Return JSON: {"results":[{"id":int,"answer":str,"ambiguous":bool}]}', "results")
    got = {r["id"]: r for r in out}
    return [i in got and not got[i]["ambiguous"] and got[i]["answer"] == q["answer"]
            for i, q in enumerate(qs)]
