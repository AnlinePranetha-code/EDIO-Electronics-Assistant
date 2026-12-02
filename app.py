import base64
import html
import sys
import time
import uuid
from pathlib import Path

import streamlit as st

# --------------------------------------------------
# PATHS AND BACKEND
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "ediox_icon.png"

sys.path.insert(0, str(BASE_DIR / "src"))

from hybrid_search import get_answer  # noqa: E402

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="EDIOX | Electronics Assistant",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "E",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

st.session_state.setdefault("history", [])      # list of conversation dicts
st.session_state.setdefault("mode", "Theory")
st.session_state.setdefault("pending_id", None)  # item currently being answered
st.session_state.setdefault("focus_id", None)    # item selected from history
st.session_state.setdefault("question_input", "")

# --------------------------------------------------
# HELPERS
# --------------------------------------------------

STARTERS = [
    {
        "title": "BJT Q-point stabilization",
        "tag": "Theory · Semiconductor Devices",
        "prompt": "Explain how voltage-divider biasing stabilizes the Q-point of a BJT amplifier.",
    },
    {
        "title": "Thevenin equivalent solver",
        "tag": "Numerical · Circuit Analysis",
        "prompt": "Find the Thevenin equivalent voltage and resistance across terminals a-b for a bridge circuit.",
    },
]

BOLT_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#003543" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>'
)

BOOK_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#087F9C" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/></svg>'
)

EMBLEM_SVG = """
<svg width="56" height="56" viewBox="0 0 56 56" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="10" y="12" width="36" height="32" rx="10" stroke="#087F9C" stroke-width="2.75" fill="#FFFFFF"/>
  <path d="M28 6V12" stroke="#064B70" stroke-width="2.75" stroke-linecap="round"/>
  <circle cx="28" cy="5.5" r="2.5" fill="#087F9C"/>
  <path d="M6 28H10M46 28H50" stroke="#064B70" stroke-width="2.75" stroke-linecap="round"/>
  <circle cx="21" cy="25" r="2.5" fill="#064B70"/>
  <circle cx="35" cy="25" r="2.5" fill="#064B70"/>
  <path d="M20 34C22.2 36.4 33.8 36.4 36 34" stroke="#087F9C" stroke-width="2.5" stroke-linecap="round"/>
  <path d="M16 44L19 49M40 44L37 49" stroke="#087F9C" stroke-width="2.25" stroke-linecap="round"/>
</svg>
"""


def esc(text) -> str:
    return html.escape(str(text if text is not None else ""))


def label_safe(text: str) -> str:
    """Escape markdown characters so button labels render literally."""
    for ch in ("\\", "_", "*", "`", "[", "]"):
        text = text.replace(ch, "\\" + ch)
    return text


def time_ago(ts: float) -> str:
    seconds = int(time.time() - ts)
    if seconds < 60:
        return "Just now"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{seconds // 86400}d ago"


def short(text: str, n: int = 60) -> str:
    return text if len(text) <= n else text[:n].rstrip() + "..."


def logo_html() -> str:
    if LOGO_PATH.exists():
        data = base64.b64encode(LOGO_PATH.read_bytes()).decode()
        inner = f'<img src="data:image/png;base64,{data}" width="64" height="64" alt="EDIOX"/>'
    else:
        inner = EMBLEM_SVG
    return f'<div class="logo-box">{inner}</div>'


def set_mode(mode: str):
    st.session_state.mode = mode


def use_starter(prompt: str, mode: str):
    st.session_state.question_input = prompt
    st.session_state.mode = mode


def focus_item(item_id: str):
    st.session_state.focus_id = item_id


def clear_focus():
    st.session_state.focus_id = None


def delete_item(item_id: str):
    st.session_state.history = [h for h in st.session_state.history if h["id"] != item_id]
    if st.session_state.focus_id == item_id:
        st.session_state.focus_id = None
    if st.session_state.pending_id == item_id:
        st.session_state.pending_id = None


def clear_history():
    st.session_state.history = []
    st.session_state.focus_id = None
    st.session_state.pending_id = None


def references_html(references) -> str:
    if not references:
        return ""
    cards = ""
    for ref in references:
        snippet = esc(short((ref.get("content") or "").replace("\n", " "), 140))
        cards += (
            '<div class="ref-card">'
            f'<p class="ref-title">{esc(ref.get("textbook", "Textbook"))}</p>'
            f'<p class="ref-sub">PDF Page {esc(ref.get("page", "?"))}</p>'
            f'<p class="ref-snippet">{snippet}</p>'
            "</div>"
        )
    return (
        '<div class="ref-block">'
        f'<div class="ref-heading">{BOOK_SVG}<span>Textbook References</span></div>'
        f'<div class="ref-grid">{cards}</div>'
        "</div>"
    )


def numerical_html(answer: dict) -> str:
    steps = [
        ("1. Formula", answer.get("formula"), False),
        ("2. Unknown", answer.get("unknown"), False),
        ("3. Substitutions", answer.get("substitutions"), False),
        ("4. Exact Answer", answer.get("answer"), True),
        ("5. Final Answer", answer.get("decimal_answer"), True),
    ]
    rows = ""
    for title, value, highlight in steps:
        if value in (None, ""):
            continue
        cls = "step-code highlight" if highlight else "step-code"
        rows += (
            '<div class="step-row">'
            f'<span class="step-label">{esc(title)}</span>'
            f'<code class="{cls}">{esc(value)}</code>'
            "</div>"
        )
    return f'<div class="step-block">{rows}</div>'


def render_user_bubble(text: str):
    st.markdown(f'<div class="user-bubble"><p>{esc(text)}</p></div>', unsafe_allow_html=True)


def render_loader(placeholder):
    placeholder.markdown(
        '<div class="loader" role="progressbar">'
        '<span class="spinner"></span>'
        "<span>Searching textbooks and preparing your answer...</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_answer_card(item: dict):
    badge = item.get("mode", "Theory")
    with st.container(key=f"ans_{item['id']}"):
        st.markdown(
            '<div class="ans-header">'
            f'<div class="ans-title"><span class="ans-icon">{BOLT_SVG}</span>'
            "<span>EDIOX Solution</span></div>"
            f'<span class="badge">{esc(badge)}</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        answer = item["answer"]
        if isinstance(answer, dict):
            st.markdown(numerical_html(answer), unsafe_allow_html=True)
        else:
            st.markdown(str(answer))
        refs = references_html(item.get("references"))
        if refs:
            st.markdown(refs, unsafe_allow_html=True)


def answer_question(item: dict):
    """Run the backend for one conversation item and store the result."""
    try:
        answer, references, is_numerical = get_answer(item["question"])
        item["mode"] = "Numerical" if is_numerical else "Theory"
        item["answer"] = answer if isinstance(answer, dict) else str(answer)
        item["references"] = references or []
    except Exception as e:  # noqa: BLE001
        item["answer"] = f"Unable to generate an answer: {e}"
        item["references"] = []


# --------------------------------------------------
# CUSTOM CSS (design tokens from the HTML mockups)
# --------------------------------------------------

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Inter', sans-serif;
}

.stApp { background: #ffffff; color: #181C1E; }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

.block-container {
    padding-top: 0 !important;
    padding-bottom: 2rem !important;
    max-width: 100% !important;
}

/* ---------- LEFT SIDEBAR ---------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #087F9C 0%, #064B70 100%);
    border-right: none;
}
section[data-testid="stSidebar"] * { color: #ffffff !important; }

.sb-brand { font-size: 22px; font-weight: 800; letter-spacing: -0.3px; padding: 8px 0 28px 0; }
.sb-brand span { color: #DDF5FF !important; }
.sb-label {
    font-size: 11px; font-weight: 500; letter-spacing: 0.2px;
    text-transform: uppercase; margin-bottom: 8px;
}

section[data-testid="stSidebar"] .stButton button {
    width: 100%;
    min-height: 52px;
    border-radius: 12px;
    justify-content: flex-start;
    font-size: 14px;
    font-weight: 600;
    background: rgba(6, 75, 112, 0.45);
    border: 1px solid rgba(255, 255, 255, 0.25);
    transition: background 150ms ease-out;
}
section[data-testid="stSidebar"] .stButton button:hover {
    background: rgba(6, 75, 112, 0.7);
}
/* selected mode (primary) */
section[data-testid="stSidebar"] .stButton button[kind="primary"],
section[data-testid="stSidebar"] .stButton [data-testid="stBaseButton-primary"] {
    background: #ffffff !important;
    border-color: #ffffff !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.15);
}
section[data-testid="stSidebar"] .stButton button[kind="primary"] *,
section[data-testid="stSidebar"] .stButton [data-testid="stBaseButton-primary"] * {
    color: #064B70 !important;
}

.sb-footer {
    border-top: 1px solid rgba(255, 255, 255, 0.25);
    padding-top: 20px; margin-top: 48px;
}
.sb-footer .t { font-size: 12px; font-weight: 500; }
.sb-footer .d { font-size: 12px; margin-top: 4px; }

/* ---------- TOP HEADER ---------- */
.topbar {
    display: flex; align-items: center; justify-content: space-between;
    padding: 16px 8px; border-bottom: 1px solid #DAE4E9; margin-bottom: 24px;
}
.topbar .side { width: 180px; display: flex; }
.topbar .side.right { justify-content: flex-end; }
.mode-pill {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 12px; border-radius: 9999px;
    background: #DDF5FF; color: #003543;
    font-size: 12px; font-weight: 500;
}
.mode-pill .dot { width: 8px; height: 8px; border-radius: 50%; background: #087F9C; }
.brand { font-size: 22px; font-weight: 800; letter-spacing: -0.2px; color: #000; }
.brand span { color: #087F9C; }

/* ---------- WELCOME ---------- */
.welcome { text-align: center; max-width: 640px; margin: 24px auto 8px auto; }
.logo-box {
    width: 96px; height: 96px; margin: 0 auto 24px auto;
    border-radius: 24px; background: rgba(221, 245, 255, 0.6);
    border: 1px solid #DAE4E9; display: flex; align-items: center; justify-content: center;
    box-shadow: 0 1px 2px rgba(0,0,0,0.06);
}
.welcome h1 {
    font-size: 36px; line-height: 44px; font-weight: 700; letter-spacing: -0.5px;
    color: #181C1E; margin: 0 0 16px 0; padding: 0;
}
.welcome p { font-size: 16px; line-height: 26px; color: #3E484D; margin: 0; }

.st-key-starters { max-width: 640px; margin: 16px auto 0 auto; }
.st-key-starters button {
    width: 100%; text-align: left; justify-content: flex-start;
    background: #F6FAFC; border: 1px solid #DAE4E9; border-radius: 12px;
    padding: 14px 16px; min-height: 64px;
    transition: all 150ms ease-out;
}
.st-key-starters button:hover { border-color: #087F9C; background: rgba(221, 245, 255, 0.5); }
.st-key-starters button p { white-space: pre-line; text-align: left; font-size: 12px; color: #3E484D; line-height: 18px; }
.st-key-starters button p::first-line { font-size: 14px; font-weight: 600; color: #181C1E; }

/* ---------- THREAD ---------- */
.user-bubble {
    margin-left: auto; max-width: 36rem; width: fit-content;
    background: #064B70; color: #ffffff;
    padding: 14px 24px; border-radius: 16px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.12);
    margin-bottom: 16px;
}
.user-bubble p { margin: 0; font-size: 14px; line-height: 22px; color: #ffffff; }

.loader {
    display: inline-flex; align-items: center; gap: 16px;
    padding: 12px 16px; border-radius: 16px;
    background: #F6FAFC; border: 1px solid #DAE4E9;
    font-size: 14px; color: #3E484D; margin-bottom: 16px;
}
.spinner {
    width: 20px; height: 20px; border-radius: 50%;
    border: 2px solid #DDF5FF; border-top-color: #087F9C;
    animation: spin 0.8s linear infinite; flex-shrink: 0;
}
@keyframes spin { to { transform: rotate(360deg); } }

[class*="st-key-ans_"] {
    background: #ffffff; border: 1px solid #DAE4E9; border-radius: 16px;
    padding: 24px; box-shadow: 0 1px 2px rgba(0,0,0,0.06); margin-bottom: 16px;
}
[class*="st-key-ans_"] [data-testid="stMarkdownContainer"] p,
[class*="st-key-ans_"] [data-testid="stMarkdownContainer"] li {
    font-size: 14px; line-height: 22px; color: #181C1E;
}
.ans-header {
    display: flex; align-items: center; justify-content: space-between;
    padding-bottom: 8px; border-bottom: 1px solid #DAE4E9; margin-bottom: 8px;
}
.ans-title { display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; color: #181C1E; }
.ans-icon {
    width: 28px; height: 28px; border-radius: 6px; background: #DDF5FF;
    display: inline-flex; align-items: center; justify-content: center;
}
.badge {
    padding: 2px 10px; border-radius: 9999px; background: #DDF5FF;
    color: #003543; font-size: 11px; font-weight: 500;
}

.step-block {
    background: #F6FAFC; border: 1px solid #DAE4E9; border-radius: 12px;
    padding: 16px; display: flex; flex-direction: column; gap: 8px; margin: 8px 0;
}
.step-row { display: flex; flex-direction: column; gap: 4px; padding-top: 8px; border-top: 1px solid #DAE4E9; }
.step-row:first-child { border-top: none; padding-top: 0; }
.step-label { font-size: 12px; font-weight: 500; color: #3E484D; }
.step-code {
    font-family: 'JetBrains Mono', monospace; font-size: 13px; font-weight: 500;
    color: #181C1E; background: transparent; padding: 0; white-space: pre-wrap;
    font-variant-numeric: tabular-nums;
}
.step-code.highlight { color: #064B70; font-weight: 600; }

.ref-block { padding-top: 16px; border-top: 1px solid #DAE4E9; margin-top: 16px; }
.ref-heading {
    display: flex; align-items: center; gap: 6px;
    font-size: 12px; font-weight: 500; color: #3E484D; margin-bottom: 8px;
}
.ref-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 8px; }
.ref-card { padding: 10px 16px; border-radius: 12px; background: #F6FAFC; border: 1px solid #DAE4E9; }
.ref-card p { margin: 0; }
.ref-title { font-size: 12px; font-weight: 500; color: #181C1E; }
.ref-sub { font-size: 12px; color: #3E484D; }
.ref-snippet { font-size: 12px; color: #6F797D; margin-top: 4px !important; }

/* ---------- INPUT ---------- */
.stTextInput input {
    color: #181C1E !important; -webkit-text-fill-color: #181C1E !important;
    background: #ffffff !important; border: 1px solid #DAE4E9 !important;
    border-radius: 24px !important; min-height: 54px; padding: 0 24px !important;
    font-size: 16px !important; box-shadow: 0 1px 2px rgba(0,0,0,0.06);
}
.stTextInput input::placeholder { color: #6F797D !important; -webkit-text-fill-color: #6F797D !important; opacity: 1 !important; }
.stTextInput input:focus { border-color: #087F9C !important; box-shadow: 0 0 0 2px rgba(8,127,156,0.2) !important; }
div[data-testid="stForm"] { border: none; padding: 0; }

.stFormSubmitButton button {
    min-height: 54px; width: 100%;
    background: #087F9C !important; color: #ffffff !important;
    border: none !important; border-radius: 24px !important;
    font-size: 14px !important; font-weight: 600 !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.12); transition: background 150ms ease-out;
}
.stFormSubmitButton button:hover { background: #064B70 !important; }

/* ---------- RIGHT HISTORY PANEL ---------- */
.st-key-history_panel {
    background: #EAF7FB; border-left: 1px solid #DAE4E9;
    border-radius: 16px; padding: 24px; min-height: 80vh;
}
.history-heading { font-size: 18px; font-weight: 600; color: #181C1E; }
.st-key-history_panel p, .st-key-history_panel span { color: #181C1E; }

.st-key-clear_all button {
    background: transparent !important; border: none !important; box-shadow: none !important;
    color: #064B70 !important; font-size: 12px; font-weight: 500; padding: 0;
    justify-content: flex-end;
}
.st-key-clear_all button:hover { text-decoration: underline; }
.st-key-clear_all button * { color: #064B70 !important; }

[class*="st-key-hcard_"] {
    background: #ffffff; border: 1px solid #DAE4E9; border-radius: 12px;
    padding: 8px 8px 8px 12px; box-shadow: 0 1px 2px rgba(0,0,0,0.06);
    margin-bottom: 8px; transition: border-color 150ms ease-out;
}
[class*="st-key-hcard_"]:hover { border-color: #087F9C; }
[class*="st-key-hcard_"].st-key-hactive, [class*="st-key-hcard_active_"] { border-color: #087F9C; }

[class*="st-key-hcard_"] button {
    background: transparent !important; border: none !important; box-shadow: none !important;
    padding: 0; justify-content: flex-start; text-align: left; min-height: 0;
}
[class*="st-key-hcard_"] button p {
    white-space: pre-line; text-align: left; font-size: 12px; line-height: 18px; color: #3E484D;
}
[class*="st-key-hcard_"] button p::first-line { font-size: 14px; font-weight: 600; color: #181C1E; }
[class*="st-key-hdel_"] button { color: #6F797D !important; }
[class*="st-key-hdel_"] button:hover { background: #FFDAD6 !important; color: #93000A !important; border-radius: 9999px; }

.empty-history { text-align: center; color: #3E484D; font-size: 12px; padding: 32px 0; }
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------
# LEFT SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.markdown('<div class="sb-brand">EDIO<span>X</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="sb-label">Learning Mode</div>', unsafe_allow_html=True)

    st.button(
        "Theory",
        key="theory_mode",
        icon=":material/menu_book:",
        type="primary" if st.session_state.mode == "Theory" else "secondary",
        on_click=set_mode,
        args=("Theory",),
        use_container_width=True,
    )
    st.button(
        "Numerical",
        key="numerical_mode",
        icon=":material/calculate:",
        type="primary" if st.session_state.mode == "Numerical" else "secondary",
        on_click=set_mode,
        args=("Numerical",),
        use_container_width=True,
    )

    st.markdown(
        '<div class="sb-footer">'
        '<div class="t">Textbook-Grounded AI</div>'
        '<div class="d">Answers cite standard electronics references.</div>'
        "</div>",
        unsafe_allow_html=True,
    )

# --------------------------------------------------
# THREE-PANEL LAYOUT (sidebar | chat | history)
# --------------------------------------------------

main_area, right_area = st.columns([3.6, 1.2], gap="medium")

# --------------------------------------------------
# MAIN CHAT AREA
# --------------------------------------------------

with main_area:
    # Top bar: mode pill | EDIOX | spacer
    st.markdown(
        '<div class="topbar">'
        f'<div class="side"><span class="mode-pill"><span class="dot"></span>'
        f'{esc(st.session_state.mode)} Mode</span></div>'
        '<div class="brand">EDIO<span>X</span></div>'
        '<div class="side right"></div>'
        "</div>",
        unsafe_allow_html=True,
    )

    history = st.session_state.history
    focus_id = st.session_state.focus_id
    visible = [h for h in history if focus_id is None or h["id"] == focus_id]

    # -------- Welcome state --------
    if not history:
        st.markdown(
            '<div class="welcome">'
            f"{logo_html()}"
            "<h1>What would you like to learn today?</h1>"
            "<p>Your intelligent electronics learning companion. Explore electrical circuits, "
            "semiconductor devices and numerical problems with textbook-supported answers.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
        with st.container(key="starters"):
            cols = st.columns(2)
            for col, s in zip(cols, STARTERS):
                mode = s["tag"].split(" · ")[0]
                with col:
                    st.button(
                        f"{label_safe(s['title'])}\n{label_safe(s['tag'])}",
                        key=f"starter_{s['title']}",
                        on_click=use_starter,
                        args=(s["prompt"], mode),
                        use_container_width=True,
                    )

    # -------- Active conversation --------
    if focus_id is not None and history:
        st.button("Back to full conversation", icon=":material/arrow_back:", on_click=clear_focus)

    for item in visible:
        render_user_bubble(item["question"])

        if item["id"] == st.session_state.pending_id:
            placeholder = st.empty()
            render_loader(placeholder)
            answer_question(item)
            st.session_state.pending_id = None
            st.rerun()
        else:
            render_answer_card(item)

    st.markdown("<br>", unsafe_allow_html=True)

    # -------- Question input --------
    placeholder_text = (
        "Ask a follow-up or new electronics question..."
        if history
        else "Ask an electronics theory or numerical question..."
    )
    with st.form("question_form", clear_on_submit=True):
        input_col, send_col = st.columns([8, 1])
        with input_col:
            question = st.text_input(
                "Ask your question",
                key="question_input",
                placeholder=placeholder_text,
                label_visibility="collapsed",
            )
        with send_col:
            submitted = st.form_submit_button("Send", icon=":material/send:")

    if submitted and question.strip():
        new_item = {
            "id": uuid.uuid4().hex,
            "question": question.strip(),
            "answer": "",
            "references": [],
            "mode": st.session_state.mode,
            "ts": time.time(),
        }
        st.session_state.history.append(new_item)
        st.session_state.pending_id = new_item["id"]
        st.session_state.focus_id = None
        st.rerun()

# --------------------------------------------------
# RIGHT HISTORY PANEL
# --------------------------------------------------

with right_area:
    with st.container(key="history_panel"):
        head_l, head_r = st.columns([1, 1])
        with head_l:
            st.markdown('<div class="history-heading">History</div>', unsafe_allow_html=True)
        with head_r:
            if st.session_state.history:
                st.button(
                    "Clear all history",
                    key="clear_all",
                    icon=":material/delete_sweep:",
                    on_click=clear_history,
                )

        if st.session_state.history:
            active_id = st.session_state.focus_id or st.session_state.history[-1]["id"]
            for item in reversed(st.session_state.history):
                is_active = item["id"] == active_id
                card_key = f"hcard_active_{item['id']}" if is_active else f"hcard_{item['id']}"
                with st.container(key=card_key):
                    c1, c2 = st.columns([6, 1], vertical_alignment="center")
                    with c1:
                        tag = "Active" if is_active else time_ago(item["ts"])
                        st.button(
                            f"{label_safe(short(item['question'], 70))}\n"
                            f"{item.get('mode', 'Theory')} · {tag}",
                            key=f"open_{item['id']}",
                            on_click=focus_item,
                            args=(item["id"],),
                            use_container_width=True,
                        )
                    with c2:
                        st.button(
                            "",
                            key=f"hdel_{item['id']}",
                            icon=":material/delete:",
                            on_click=delete_item,
                            args=(item["id"],),
                            help="Delete history item",
                        )
        else:
            st.markdown(
                '<div class="empty-history">No previous questions yet.</div>',
                unsafe_allow_html=True,
            )