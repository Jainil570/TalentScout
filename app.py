"""
app.py — Streamlit frontend for the TalentScout AI Hiring Assistant.

Run with:
    streamlit run app.py
"""

import streamlit as st

from chatbot import State, process_user_input, _empty_candidate
from prompts import GREETING_MESSAGE
from utils import analyze_sentiment, detect_exit_intent

# ========================== Page configuration =============================

st.set_page_config(
    page_title="TalentScout — AI Hiring Assistant",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ========================== Custom CSS =====================================

st.markdown(
    """
    <style>
    /* ---------- Global typography ---------- */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* ---------- Header gradient ---------- */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
        text-align: center;
    }
    .main-header h1 { margin: 0; font-size: 1.8rem; font-weight: 700; }
    .main-header p  { margin: 0.3rem 0 0; opacity: 0.9; font-size: 0.95rem; }

    /* ---------- Sidebar styling ---------- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e1e2f 0%, #2d2d44 100%);
    }
    section[data-testid="stSidebar"] * { color: #e0e0e0 !important; }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 { color: #ffffff !important; }

    /* ---------- Sentiment badge ---------- */
    .sentiment-badge {
        display: inline-block;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-top: 0.3rem;
    }
    .sentiment-positive { background: #d4edda; color: #155724; }
    .sentiment-neutral  { background: #fff3cd; color: #856404; }
    .sentiment-negative { background: #f8d7da; color: #721c24; }

    /* ---------- Chat message tweaks ---------- */
    .stChatMessage { border-radius: 12px; }

    /* ---------- Info card ---------- */
    .info-card {
        background: rgba(102, 126, 234, 0.08);
        border-left: 4px solid #667eea;
        border-radius: 8px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.8rem;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ========================== Header =========================================

st.markdown(
    """
    <div class="main-header">
        <h1>🤖 TalentScout — AI Hiring Assistant</h1>
        <p>Intelligent Candidate Screening Chatbot</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ========================== Sidebar ========================================

with st.sidebar:
    st.markdown("## 📋 About")
    st.markdown(
        """
        <div class="info-card">
        <strong>TalentScout</strong> is a fictional recruitment agency.
        This AI assistant conducts initial candidate screening by collecting
        your background information and generating tailored technical
        interview questions.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### 🔄 Conversation Flow")
    st.markdown(
        """
        1. **Greeting** — Introduction  
        2. **Info Collection** — Name, email, phone, experience, role, location  
        3. **Tech Stack** — List your technologies  
        4. **Questions** — AI-generated screening questions  
        5. **Wrap Up** — Type *done* / *exit* to finish  
        """
    )

    st.markdown("---")

    # Sentiment badge (bonus)
    sentiment = st.session_state.get("sentiment", "Neutral")
    badge_class = f"sentiment-{sentiment.lower()}"
    emoji_map = {"Positive": "😊", "Neutral": "😐", "Negative": "😟"}
    st.markdown(
        f"### 💡 Candidate Sentiment\n"
        f'<span class="sentiment-badge {badge_class}">'
        f'{emoji_map.get(sentiment, "😐")} {sentiment}</span>',
        unsafe_allow_html=True,
    )

    st.markdown("---")

    # Quick-fill demo mode
    st.markdown("### ⚡ Quick Fill (Demo)")
    st.caption("Skip the form — jump straight to tech questions.")
    demo_tech = st.text_input(
        "Tech stack (comma-separated)",
        value="Python, Django, React",
        key="demo_tech_input",
    )
    if st.button("🚀 Skip to Questions", use_container_width=True):
        from utils import parse_tech_stack
        from chatbot import generate_tech_questions, _empty_candidate
        techs = parse_tech_stack(demo_tech)
        if techs:
            candidate = _empty_candidate()
            candidate["name"] = "Demo User"
            candidate["email"] = "demo@example.com"
            candidate["phone"] = "0000000000"
            candidate["experience"] = "3"
            candidate["desired_role"] = "Software Engineer"
            candidate["location"] = "Demo City"
            candidate["tech_stack"] = techs

            # Reset session and show loading
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.session_state.messages = [
                {"role": "assistant", "content": GREETING_MESSAGE},
                {"role": "assistant", "content":
                    f"✅ **Quick-fill active!** Generating questions for: "
                    f"**{', '.join(techs)}**...\n\n_Please wait…_"},
            ]
            st.session_state.candidate = candidate
            st.session_state.current_state = State.COLLECT_TECH_STACK
            st.session_state.sentiment = "Neutral"
            # Simulate the tech-stack submission
            from chatbot import process_user_input
            bot_reply, next_state, updated = process_user_input(
                demo_tech,
                State.COLLECT_TECH_STACK,
                candidate,
            )
            st.session_state.messages.append(
                {"role": "assistant", "content": bot_reply}
            )
            st.session_state.current_state = next_state
            st.session_state.candidate = updated
            st.rerun()

    st.markdown("---")

    # Reset button
    if st.button("🔄 Start New Screening", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# ========================== Session state init =============================

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": GREETING_MESSAGE}
    ]
    st.session_state.current_state = State.COLLECT_NAME
    st.session_state.candidate = _empty_candidate()
    st.session_state.sentiment = "Neutral"

# ========================== Render chat history ============================

for msg in st.session_state.messages:
    avatar = "🤖" if msg["role"] == "assistant" else "👤"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# ========================== User input handling ============================

if user_input := st.chat_input("Type your message here…"):
    # Show user message immediately
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="👤"):
        st.markdown(user_input)

    # Update sentiment (bonus)
    st.session_state.sentiment = analyze_sentiment(user_input)

    # Process through the state machine
    bot_reply, next_state, updated_candidate = process_user_input(
        user_input,
        st.session_state.current_state,
        st.session_state.candidate,
    )

    # Update session state
    st.session_state.current_state = next_state
    st.session_state.candidate = updated_candidate

    # Display bot reply
    st.session_state.messages.append({"role": "assistant", "content": bot_reply})
    with st.chat_message("assistant", avatar="🤖"):
        st.markdown(bot_reply)

    # Force rerun to update sidebar sentiment badge
    st.rerun()
