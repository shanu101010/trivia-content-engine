import random
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from engine import generate_mixed, judge, ANGLES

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

msg = game(questions=s.qs, reply=s.reply, error=s.error, key="game", default=None)

if msg and msg["id"] != s.reply:
    s.liked += msg["liked"]
    s.disliked += msg["disliked"]
    s.qs, s.error = [], ""
    try:
        # Pick 1 fresh angle from each category for a true mixed bag
        picks = []
        for topic_name, angles in ANGLES.items():
            fresh = [x for x in angles if x not in s.used]
            if not fresh:
                s.used = [x for x in s.used if x not in angles]
                fresh = angles
            chosen = random.choice(fresh)
            s.used.append(chosen)
            picks.append((topic_name, chosen))

        random.shuffle(picks)

        # Generate 2 questions per angle (8 total), judge each against its own source
        batch = []
        for topic_name, angle in picks:
            qs = generate_mixed(angle, n=2, liked=s.liked, disliked=s.disliked, avoid=s.asked)
            if not qs:
                continue
            verdicts = judge(angle, qs)
            for q, ok in zip(qs, verdicts):
                if ok:
                    q["topic"] = topic_name
                    q["angle"] = angle
                    batch.append(q)

        # Interleave so no two consecutive questions share a topic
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
