import json
import re
from pathlib import Path

import requests
import streamlit as st

st.set_page_config(
    page_title="Hariharan Personal AI",
    page_icon="🤖",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "hariharan_personal_data.json"

# ---------------- DESIGN ----------------

st.markdown("""
<style>
.stApp {
    background: radial-gradient(ellipse at 50% -15%,
    #1b3153 0%, #0b1425 42%, #070c17 100%);
    color: #edf5ff;
}
[data-testid="stHeader"] {background: transparent;}
.block-container {
    max-width: 1180px;
    padding-top: 2rem;
    padding-bottom: 5rem;
}
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#0d1729,#09111f);
}
.hero {
    text-align: center;
    padding: 26px 20px;
    border: 1px solid rgba(117,185,255,.18);
    border-radius: 26px;
    background: linear-gradient(135deg,
    rgba(35,66,108,.58),rgba(20,29,54,.68));
    margin-bottom: 22px;
}
.hero h1 {color:#bdefff;}
.hero p {color:#aebdd2;}
div[data-testid="stChatMessage"] {
    background: rgba(24,39,63,.72);
    border: 1px solid rgba(144,176,222,.1);
    border-radius: 17px;
    padding: 13px 16px;
    margin: 12px 0;
}
.stChatInput textarea {
    background:#101c30 !important;
    color:#f5f9ff !important;
}
</style>
""", unsafe_allow_html=True)


# ---------------- LOAD PERSONAL DATA ----------------

@st.cache_data(show_spinner=False)
def load_data():
    if not DATA_FILE.exists():
        return []

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return data if isinstance(data, list) else []


personal_data = load_data()


# ---------------- QUESTION NORMALIZATION ----------------

def normalize(text):
    return re.sub(
        r"[^a-z0-9 ]+",
        " ",
        str(text).lower()
    ).strip()


# ---------------- PERSONAL QUESTION MATCHING ----------------

STOP = {"what", "is", "my", "the", "me", "tell", "who", "are", "a", "an", "of", "i",
        "am", "do", "does", "did", "which", "where", "when", "how", "your", "about",
        "please", "can", "you", "enna", "yaaru", "ennoda", "en", "sollu", "iruku", "irukku"}

SYN = {
    "dad": "father", "appa": "father", "mom": "mother", "amma": "mother",
    "anna": "brother", "thambi": "brother", "akka": "sister", "thangai": "sister",
    "peru": "name", "ooru": "native", "hometown": "native", "from": "native",
    "studying": "study", "studied": "study", "born": "birth", "birthday": "birth",
    "dob": "birth", "favorite": "favourite", "color": "colour", "goal": "aim",
    "ambition": "aim", "old": "age", "mail": "email",
}


def tokens(text):
    words = [SYN.get(w, w) for w in normalize(text).split()]
    return {w for w in words if w not in STOP}


def to_you(text):
    # JSON answers are written in first person; reply in second person
    rules = [
        (r"\bI am\b", "you are", 0),
        (r"\bI'm\b", "you're", 0),
        (r"\bI was\b", "you were", 0),
        (r"\bI've\b", "you've", 0),
        (r"\bI'll\b", "you'll", 0),
        (r"\bI\b", "you", 0),
        (r"\bmyself\b", "yourself", re.I),
        (r"\bmine\b", "yours", re.I),
        (r"\bmy\b", "your", re.I),
        (r"\bme\b", "you", re.I),
    ]

    for pattern, repl, flags in rules:
        text = re.sub(
            pattern,
            lambda m, r=repl: r.capitalize() if m.group(0)[0].isupper() and m.group(0)[0] != "I" else r,
            text,
            flags=flags
        )

    return re.sub(
        r"(^|[.!?]\s+)([a-z])",
        lambda m: m.group(1) + m.group(2).upper(),
        text
    )


def personal_answer(question):
    q = tokens(question)
    if not q:
        return None

    # rare words (father, cgpa) weigh more than common words (name)
    row_tokens = [tokens(r.get("question", "")) for r in personal_data]
    df = {}
    for t in row_tokens:
        for w in t:
            df[w] = df.get(w, 0) + 1

    best, best_score = None, 0
    for row, r in zip(personal_data, row_tokens):
        common = q & r
        if not common or len(common) / len(q) < 0.6:
            continue
        score = sum(1 / df[w] for w in common)
        if score > best_score:
            best, best_score = row, score

    if best:
        return to_you(str(best.get("answer", "")))

    return (
        "Sorry Hariharan, un personal details pathi mattum dhaan "
        "naan pathil solven. 🙂"
    )


# ---------------- GREETING RESPONSES ----------------

def greeting_answer(question):

    q = normalize(question)

    greetings = [
        "hi", "hii", "hiii", "hello",
        "hey", "vanakkam"
    ]

    if q in greetings:
        return (
            "Hey Hariharan! 👋 "
            "How are you? I'm your Personal AI Assistant. "
            "Ask me anything about yourself!"
        )

    if q in ["good morning", "good afternoon", "good evening", "good night"]:
        return f"{q.title()}, Hariharan! 😊 How can I help you?"

    if q in ["bye", "byee", "goodbye", "good bye", "see you", "see ya",
             "tata", "ta ta", "poitu varen", "later"]:
        return "Bye Hariharan! 👋 See you soon. Take care! 😊"

    if q in ["thank you", "thanks", "thank u"]:
        return "You're welcome, Hariharan! 😊"

    return None


# ---------------- ERODE IMAGE ----------------

@st.cache_data(ttl=3600, show_spinner=False)
def get_erode_image():

    try:
        url = "https://en.wikipedia.org/api/rest_v1/page/summary/Erode"

        response = requests.get(
            url,
            headers={"User-Agent": "HariharanPersonalAI/1.0"},
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        image = data.get("originalimage") or data.get("thumbnail")

        if image:
            return image.get("source")

    except requests.RequestException:
        pass

    return None


def is_erode(answer):

    return "erode" in answer.lower()


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.markdown("## ✦ HARIHARAN AI")

    st.caption("PERSONAL ASSISTANT")

    st.divider()

    st.markdown("### Profile")

    st.markdown("**Hariharan M**")

    st.caption("CSE (AI & ML) · 3rd Year")

    st.caption("Erode, Tamil Nadu")

    st.metric("Personal records", len(personal_data))

    st.divider()

    st.caption(
        "Personal answers work using your local JSON dataset."
    )

    if st.button("Clear conversation", use_container_width=True):

        st.session_state.messages = []

        st.rerun()


# ---------------- MAIN INTERFACE ----------------

st.markdown("""
<div class="hero">
    <h1>✦ HARIHARAN PERSONAL AI</h1>
    <p>Your personal knowledge, one conversation away.</p>
    <span class="pill">● SYSTEM ONLINE</span>
    <span class="pill">🔒 PERSONAL DATA LOCAL</span>
</div>
""", unsafe_allow_html=True)


if not personal_data:

    st.error(
        "Personal dataset missing. "
        "Keep hariharan_personal_data.json beside app.py."
    )

    st.stop()


# ---------------- CHAT HISTORY ----------------

if "messages" not in st.session_state:

    st.session_state.messages = []


def display_message(msg):

    with st.chat_message(
        msg["role"],
        avatar="🧑🏻" if msg["role"] == "user" else "🤖"
    ):

        st.markdown(msg["content"])

        if msg.get("show_erode_image"):

            image_url = get_erode_image()

            if image_url:

                st.image(
                    image_url,
                    caption="Erode, Tamil Nadu, India",
                    use_container_width=True
                )

            else:

                st.info(
                    "Erode information found, "
                    "but an image could not be loaded right now."
                )


for message in st.session_state.messages:

    display_message(message)


# ---------------- CHAT PROCESSING ----------------

question = st.chat_input(
    "Ask about yourself..."
)


if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    response = greeting_answer(question)
    show_erode_image = False

    if response is None:
        response = personal_answer(question)
        show_erode_image = "native" in tokens(question) and is_erode(response)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response,
        "show_erode_image": show_erode_image
    })

    st.rerun()


st.caption(
    "Personal facts come from your local JSON dataset."
)