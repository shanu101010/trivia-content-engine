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
            # Single topic clicked: only pull from that topic
            fresh = [x for x in ANGLES[chosen_topic] if x not in s.used]
            if not fresh:
                s.used = [x for x in s.used if x not in ANGLES[chosen_topic]]
                fresh = ANGLES[chosen_topic]
            angle = random.choice(fresh)
            s.used.append(angle)
            s.qs = fetch_angle(chosen_topic, angle, 6, s.liked, s.disliked, s.asked)
        else:
            # Mixed Bag clicked: fetch all 4 topics in parallel for speed
            picks = []
            for topic_name, angles in ANGLES.items():
                fresh = [x for x in angles if x not in s.used]
                if not fresh:
                    s.used = [x for x in s.used if x not in angles]
                    fresh = angles
                angle = random.choice(fresh)
                s.used.append(angle)
                picks.append((topic_name, angle))

            batch = []
            with ThreadPoolExecutor(max_workers=4) as ex:
                futs = [
                    ex.submit(fetch_angle, t, a, 2, s.liked, s.disliked, s.asked)
                    for t, a in picks
                ]
                for f in as_completed(futs):
                    batch.extend(f.result())

            # Interleave so consecutive questions don't share a topic
            by_topic = {}
            for q in batch:
                by_topic.setdefault(q["topic"], []).append(q)
            mixed = []
            while any(by_topic.values()):
                keys = list(by_topic.keys())
                random.shuffle(keys)
                for k in keys:
                    if by_topic[k]:
                        mixed.append(by_topic[k].pop(0))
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
