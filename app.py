import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from engine import generate, judge, ANGLES

st.set_page_config(page_title="Swipe trivia", page_icon="🎯", layout="wide")
st.markdown("""<style>
header, footer {visibility:hidden}
.stApp {background:#0d0b1e}
.block-container {padding:0; max-width:100%}
iframe, [data-testid="stElementContainer"] {width:100% !important}
[data-testid="stVerticalBlock"] {gap:0}
</style>""", unsafe_allow_html=True)
game = components.declare_component("swipe_game", path=str(Path(__file__).parent / "frontend"))

s = st.session_state
for key, value in {"qs": [], "reply": 0, "error": "", "liked": [], "disliked": [], "asked": [], "used": []}.items():
    s.setdefault(key, value)

def pick_fresh(topic_name, k):
    pool = ANGLES[topic_name]
    fresh = [x for x in pool if x not in s.used]
    if len(fresh) < k:
        s.used = [x for x in s.used if x not in pool]
        fresh = list(pool)
    chosen = random.sample(fresh, min(k, len(fresh)))
    s.used.extend(chosen)
    return [(topic_name, a) for a in chosen]

def fetch_angle(topic_name, angle, n, liked, disliked, avoid):
    qs = generate(angle, n=n, liked=liked, disliked=disliked, avoid=avoid)
    if not qs:
        return []
    verdicts = judge(angle, qs)
    out = []
    for q, ok in zip(qs, verdicts):
        if ok:
            q["topic"] = topic_name
            q["angle"] = angle
            out.append(q)
    return out

msg = game(questions=s.qs, reply=s.reply, error=s.error, key="game", default=None)

if msg and msg["id"] != s.reply:
    s.liked += msg["liked"]
    s.disliked += msg["disliked"]
    s.qs, s.error = [], ""
    chosen_topic = msg.get("topic", "Mixed Bag")
    try:
        if chosen_topic in ANGLES:
            # Pick 3 different movies/sub-topics within the chosen category (2 Qs each)
            picks = pick_fresh(chosen_topic, 3)
            per_angle = 2
        else:
            # Mixed Bag: pick 1 fresh sub-topic from each of the 4 categories (2 Qs each)
            picks = []
            for topic_name in ANGLES:
                picks.extend(pick_fresh(topic_name, 1))
            per_angle = 2

        batch = []
        with ThreadPoolExecutor(max_workers=len(picks)) as ex:
            futs = [
                ex.submit(fetch_angle, t, a, per_angle, s.liked, s.disliked, s.asked)
                for t, a in picks
            ]
            for f in as_completed(futs):
                batch.extend(f.result())

        # Interleave by angle so consecutive questions are never about the same movie/sub-topic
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

        s.qs = mixed
        s.asked += [q["question"] for q in s.qs]
        if not s.qs:
            s.error = "No question passed the check. Try again."
    except KeyError as e:
        s.error = f"Missing {e}. Check the app's Secrets."
    except Exception as e:
        s.error = f"Could not get questions: {str(e)[:200]}"
    s.reply = msg["id"]
    st.rerun()
