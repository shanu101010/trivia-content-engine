import streamlit as st
from engine import generate, judge

st.title("Swipe trivia")
s = st.session_state
s.setdefault("queue", []); s.setdefault("liked", []); s.setdefault("disliked", [])
s.setdefault("picked", None)

topic = st.selectbox("Topic", ["Cricket", "Bollywood", "Chess", "Indian space programme"])
if st.button("Get new questions"):
    with st.spinner("Writing and checking questions"):
        try:
            qs = generate(topic, liked=s.liked, disliked=s.disliked)
            s.queue = [q for q, ok in zip(qs, judge(topic, qs)) if ok]
            s.picked = None
        except Exception as e:
            st.error(f"Could not get questions. Try again in a minute. ({e})")

def rate(bucket):
    s[bucket].append(s.queue.pop(0)["question"])
    s.picked = None

if s.queue:
    q = s.queue[0]
    st.subheader(q["question"])
    for o in q["options"]:
        if st.button(o, disabled=s.picked is not None, use_container_width=True):
            s.picked = o
            st.rerun()
    if s.picked:
        if s.picked == q["answer"]: st.success("Correct")
        else: st.error(f"Answer: {q['answer']}")
    left, right = st.columns(2)
    left.button("👎 Skip", on_click=rate, args=("disliked",))
    right.button("👍 More like this", on_click=rate, args=("liked",))
