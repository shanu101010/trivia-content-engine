from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from engine import generate, judge

st.set_page_config(page_title="Swipe trivia", page_icon="🎯")
game = components.declare_component("swipe_game", path=str(Path(__file__).parent / "frontend"))

s = st.session_state
for key, value in {"qs": [], "round": 0, "saved": 0, "liked": [], "disliked": []}.items():
    s.setdefault(key, value)

st.title("🎯 Swipe trivia")
topic = st.selectbox("Pick a topic", ["Cricket", "Bollywood", "Chess", "Indian space programme"])

if st.button("Start a new round", type="primary", use_container_width=True):
    with st.spinner("Writing and checking your questions"):
        try:
            qs = generate(topic, liked=s.liked, disliked=s.disliked)
            s.qs = [q for q, ok in zip(qs, judge(topic, qs)) if ok]
            s.round += 1
            if not s.qs:
                st.warning("No question passed the check. Start another round.")
        except KeyError as e:
            st.error(f"Missing {e}. If it names GEMINI_API_KEY, add it in the app's Secrets.")
        except Exception as e:
            st.error(f"Could not get questions. Try again in a minute. ({e})")

if s.qs:
    result = game(questions=s.qs, round=s.round, key="game", default=None)
    if result and result["round"] == s.round and s.saved != s.round:
        s.liked += result["liked"]
        s.disliked += result["disliked"]
        s.saved = s.round
