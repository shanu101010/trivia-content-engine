import random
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

msg = game(questions=s.qs, reply=s.reply, error=s.error, key="game", default=None)

if msg and msg["id"] != s.reply:
    s.liked += msg["liked"]
    s.disliked += msg["disliked"]
    s.qs, s.error = [], ""
    try:
        fresh = [x for x in ANGLES[msg["topic"]] if x not in s.used]
        if not fresh:
            s.used = [x for x in s.used if x not in ANGLES[msg["topic"]]]
            fresh = ANGLES[msg["topic"]]
        angle = random.choice(fresh)
        s.used.append(angle)
        qs = generate(angle, n=6, liked=s.liked, disliked=s.disliked, avoid=s.asked)
        s.qs = [q for q, ok in zip(qs, judge(angle, qs)) if ok]
        s.asked += [q["question"] for q in s.qs]
        if not s.qs:
            s.error = "No question passed the check. Try again."
    except KeyError as e:
        s.error = f"Missing {e}. Check the app's Secrets."
    except Exception as e:
        s.error = f"Could not get questions: {str(e)[:200]}"
    s.reply = msg["id"]
    st.rerun()
