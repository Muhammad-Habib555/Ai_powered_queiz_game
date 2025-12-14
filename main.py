# ============================================
# AI QUIZ GAME APP (USER-ENTERED GEMINI API KEY)
# ============================================

import streamlit as st
from google import genai
import json

# ---------------- Page Configuration ----------------
st.set_page_config(
    page_title="AI Quiz Game",
    page_icon="🎯",
    layout="centered"
)

# ---------------- Session State Defaults ----------------
DEFAULTS = {
    "game_state": "setup",
    "categories": [],
    "difficulty": "medium",
    "num_questions": 3,
    "questions": [],
    "current_question": 0,
    "selected_answer": None,
    "score": 0,
    "show_answer": False,
    "answers": [],   # stores answered questions
    "client": None,
    "gemini_api_key": None,
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------------- Title ----------------
st.markdown(
    "<h1 style='text-align:center;'>🎯 AI Quiz Game</h1>"
    "<p style='text-align:center;'>AI-generated quizzes powered by Gemini</p>",
    unsafe_allow_html=True
)
st.divider()

# ---------------- GEMINI API KEY INPUT ----------------
if not st.session_state.gemini_api_key:
    with st.container(border=True):
        st.markdown("### 🔐 Gemini API Key")
        st.markdown(
            "Enter **your own Gemini API key**. "
            "It is used only during this session and is **never stored**."
        )

        with st.form("gemini_key_form"):
            key = st.text_input(
                "Gemini API Key",
                type="password",
                placeholder="AIzaSyxxxxxxxxxxxxxxxxxxxx",
            )
            submit = st.form_submit_button("🚀 Connect", use_container_width=True)

            if submit:
                if not key.strip():
                    st.error("❌ API key cannot be empty")
                else:
                    try:
                        st.session_state.client = genai.Client(api_key=key.strip())
                        st.session_state.gemini_api_key = key.strip()
                        st.success("✅ Gemini connected successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Invalid API key: {e}")

    st.stop()

# ---------------- Categories ----------------
AVAILABLE_CATEGORIES = [
    "Science", "History", "Geography", "Sports", "Movies", "Music",
    "Literature", "Art", "Technology", "Food", "Animals", "Space"
]

# ---------------- Generate Questions ----------------
def generate_questions():
    if not st.session_state.categories:
        st.warning("⚠️ Select at least one category")
        return

    st.session_state.game_state = "loading"

    prompt = f"""
Generate exactly {st.session_state.num_questions} quiz questions.

Categories: {', '.join(st.session_state.categories)}
Difficulty: {st.session_state.difficulty}

Return ONLY valid JSON:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": ["A", "B", "C", "D"],
      "correctAnswer": 0,
      "category": "Science"
    }}
  ]
}}
"""

    try:
        res = st.session_state.client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        data = json.loads(res.text.strip("```json").strip("```"))

        st.session_state.questions = data["questions"]
        st.session_state.current_question = 0
        st.session_state.score = 0
        st.session_state.answers = []
        st.session_state.selected_answer = None
        st.session_state.show_answer = False
        st.session_state.game_state = "playing"
        st.rerun()

    except Exception as e:
        st.error(f"❌ Failed to generate questions: {e}")
        st.session_state.game_state = "setup"

# ---------------- SETUP SCREEN ----------------
if st.session_state.game_state == "setup":
    st.header("⚙️ Game Setup")

    st.subheader("📚 Categories")
    cols = st.columns(3)
    for i, cat in enumerate(AVAILABLE_CATEGORIES):
        with cols[i % 3]:
            if st.checkbox(cat, key=f"cat_{cat}"):
                if cat not in st.session_state.categories:
                    st.session_state.categories.append(cat)
            else:
                if cat in st.session_state.categories:
                    st.session_state.categories.remove(cat)

    st.subheader("🎚️ Difficulty")
    st.session_state.difficulty = st.radio(
        "", ["easy", "medium", "hard"], index=1, horizontal=True
    )

    st.subheader("🔢 Number of Questions")
    st.session_state.num_questions = st.select_slider(
        "", options=[3, 5, 10, 15, 20], value=3
    )

    if st.button("🚀 Start Quiz", use_container_width=True, type="primary"):
        generate_questions()

# ---------------- LOADING ----------------
elif st.session_state.game_state == "loading":
    st.header("⏳ Generating Questions...")
    st.spinner("Please wait...")

# ---------------- PLAYING ----------------
elif st.session_state.game_state == "playing":
    total = len(st.session_state.questions)
    answered = len(st.session_state.answers)

    # ✅ Correct progress logic
    progress = answered / total
    st.progress(progress)

    # ✅ Question counter text
    st.caption(f"Question {st.session_state.current_question + 1} of {total}")

    q = st.session_state.questions[st.session_state.current_question]
    st.subheader(q["question"])
    st.caption(f"Category: {q['category']}")

    for i, opt in enumerate(q["options"]):
        label = f"{chr(65+i)}. {opt}"

        if st.session_state.show_answer:
            if i == q["correctAnswer"]:
                st.success(f"✅ {label}")
            elif i == st.session_state.selected_answer:
                st.error(f"❌ {label}")
            else:
                st.write(label)
        else:
            if st.button(label, use_container_width=True):
                st.session_state.selected_answer = i
                st.session_state.show_answer = True
                st.session_state.answers.append({
                    "question": q["question"],
                    "selected": i,
                    "correct": q["correctAnswer"]
                })
                if i == q["correctAnswer"]:
                    st.session_state.score += 1
                st.rerun()

    if st.session_state.show_answer:
        if st.button("Next ➡️", use_container_width=True):
            st.session_state.current_question += 1
            st.session_state.show_answer = False
            st.session_state.selected_answer = None
            if st.session_state.current_question >= total:
                st.session_state.game_state = "results"
            st.rerun()

# ---------------- RESULTS ----------------
elif st.session_state.game_state == "results":
    total = len(st.session_state.questions)
    score = st.session_state.score
    percent = round((score / total) * 100)

    st.header("🏆 Results")
    st.metric("Score", f"{score} / {total}", f"{percent}%")

    if percent >= 80:
        st.success("🎉 Excellent!")
    elif percent >= 60:
        st.info("👍 Good job!")
    else:
        st.warning("📘 Keep practicing!")

    st.divider()
    st.subheader("📊 Question Review")

    for i, ans in enumerate(st.session_state.answers):
        q = st.session_state.questions[i]
        correct = q["options"][q["correctAnswer"]]
        selected = q["options"][ans["selected"]]

        with st.expander(f"Question {i+1}"):
            st.write(q["question"])
            if selected == correct:
                st.success(f"Your Answer: {selected} ✅")
            else:
                st.error(f"Your Answer: {selected}")
                st.info(f"Correct Answer: {correct}")

    if st.button("🔄 Play Again", use_container_width=True):
        for k in DEFAULTS:
            st.session_state[k] = DEFAULTS[k]
        st.rerun()
