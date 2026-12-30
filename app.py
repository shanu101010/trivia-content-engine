import io
import struct
import zlib
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from engine import generate_round


def make_rickshaw_png():
    """Generate a crisp 16x16 RGBA pixel auto-rickshaw PNG in pure Python."""
    rows = [
        "................",
        "....kkkkkkkk....",
        "...kttttttttk...",
        "..kttttttttttk..",
        "..ksst..k..ttk..",
        "..ksst..k..ttk..",
        "..koog..k..ttk..",
        ".kcccg..k.ggtk..",
        ".kgggggggggggk..",
        ".kccggkkkggddk..",
        "..kcck...kcck...",
        "..kwkk...kkwk...",
        "..kkk.....kkk...",
        "................",
        "................",
        "................",
    ]
    pal = {
        ".": (0, 0, 0, 0),
        "k": (17, 17, 17, 255),
        "t": (155, 139, 122, 255),
        "g": (40, 184, 92, 255),
        "d": (29, 138, 69, 255),
        "s": (181, 188, 194, 255),
        "o": (232, 140, 58, 255),
        "c": (46, 53, 56, 255),
        "w": (154, 165, 160, 255),
    }
    w, h = 16, 16
    raw = b"".join(b"\x00" + b"".join(bytes(pal[ch]) for ch in row) for row in rows)

    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    return io.BytesIO(png)


st.set_page_config(page_title="Dimaag Arcade", page_icon=make_rickshaw_png(), layout="wide")
st.markdown(
    """<style>
header, footer {visibility:hidden}
.stApp {background:#0d0b1e}
.block-container {padding:0; max-width:100%}
iframe, [data-testid="stElementContainer"] {width:100% !important}
[data-testid="stVerticalBlock"] {gap:0}
</style>""",
    unsafe_allow_html=True,
)

game = components.declare_component("swipe_game", path=str(Path(__file__).parent / "frontend"))

s = st.session_state
for key, value in {
    "qs": [],
    "reply": 0,
    "error": "",
    "liked": [],
    "disliked": [],
    "asked": [],
    "used": [],
}.items():
    s.setdefault(key, value)

msg = game(questions=s.qs, reply=s.reply, error=s.error, key="game", default=None)

if isinstance(msg, dict) and msg.get("id") and msg["id"] != s.reply:
    s.liked = (s.liked + msg.get("liked", []))[-20:]
    s.disliked = (s.disliked + msg.get("disliked", []))[-20:]
    s.qs, s.error = [], ""
    chosen_topic = msg.get("topic", "Mixed Bag")
    try:
        qs, new_angles = generate_round(
            chosen_topic,
            n_questions=8,
            liked=s.liked,
            disliked=s.disliked,
            avoid=s.asked,
            used=s.used,
        )
        s.qs = qs
        s.used = (s.used + new_angles)[-60:]
        s.asked = (s.asked + [q["question"] for q in s.qs])[-60:]
        if not s.qs:
            s.error = "No questions generated. Try again."
    except KeyError as e:
        s.error = f"Missing {e}. Check the app's Secrets."
    except Exception as e:
        s.error = f"Could not get questions: {str(e)[:260]}"
    s.reply = msg["id"]
    st.rerun()
