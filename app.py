import html
import streamlit as st
from engine import generate, judge

st.set_page_config(page_title="Swipe trivia", page_icon="🎯")
st.markdown("""<style>
.stApp {background:#1e1b4b}
.stApp h1, .stApp p, .stApp label {color:#fff}
.card {background:#fff;border-radius:20px;padding:28px 22px;margin:12px 0;
       border-bottom:8px solid #f5b700}
.card div {color:#1e1b4b;font-size:1.35rem;font-weight:700;line-height:1.4}
.stButton button {width:100%;min-height:52px;border-radius:14px;background:#fff;border:0}
.stButton button p {color:#1e1b4b;font-weight:600}
.stButton button:disabled {opacity:.6}
.stButton button[kind="primary"] {background:#f5b700}
[data-testid="stAlert"] p {color:inherit}
[data-testid="stAlert"] {background:#fff;color:#1e1b4b;border-radius:14px}
</style>""", unsafe_allow_html=True)

s = st.session_state
for key, value in {"queue": [], "liked": [], "disliked": [], "picked": None,
                   "score": 0, "played": 0}.items():
    s.setdefault(key, value)

st.title("🎯 Swipe trivia")
st.write(f"Score: **{s.score} / {s.played}**")
topic = st.selectbox("Pick a topic", ["Cricket", "Bollywood", "Chess", "Indian space programme"])

if st.button("Start a new round", type="primary"):
    with st.spinner("Writing and checking your questions"):
        try:
            qs = generate(topic, liked=s.liked, disliked=s.disliked)
            s.queue = [q for q, ok in zip(qs, judge(topic, qs)) if ok]
            s.picked, s.score, s.played = None, 0, 0
            if not s.queue:
                st.warning("No question passed the check. Start another round.")
            else:
                st.rerun()
        except KeyError as e:
            st.error(f"Missing {e}. If it names GEMINI_API_KEY, add it in the app's Secrets.")
        except Exception as e:
            st.error(f"Could not get questions. Try again in a minute. ({e})")

def pick(option, answer):
    s.picked = option
    s.played += 1
    s.score += option == answer

def rate(bucket):
    s[bucket].append(s.queue.pop(0)["question"])
    s.picked = None

if s.queue:
    q = s.queue[0]
    st.write(f"{len(s.queue)} left in this round")
    st.markdown(f'<div class="card"><div>{html.escape(q["question"])}</div></div>',
                unsafe_allow_html=True)
    for i, o in enumerate(q["options"]):
        st.button(o, key=f"option{i}", disabled=s.picked is not None,
                  on_click=pick, args=(o, q["answer"]))
    if s.picked:
        if s.picked == q["answer"]:
            st.success("Correct!")
        else:
            st.error(f"Not quite. The answer is {q['answer']}")
    left, right = st.columns(2)
    left.button("👎 Skip", on_click=rate, args=("disliked",))
    right.button("👍 More like this", on_click=rate, args=("liked",))
elif s.played:
    st.success(f"Round over. You got {s.score} of {s.played}.")
else:
    st.write("Pick a topic and start a round.")
