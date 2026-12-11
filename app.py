import streamlit as st
from groq import Groq

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Study Companion",
    page_icon="📚",
    layout="wide"
)

# ==========================================
# 2. APPLICATION SETTINGS
# ==========================================

MODEL_NAME = "openai/gpt-oss-20b"

SYSTEM_PROMPT = """
You are an AI Study Companion designed to help students learn.

Your responsibilities:
- Explain academic topics in simple language.
- Use clear headings and examples.
- Break difficult concepts into smaller steps.
- Be accurate and educational.
- If you are unsure about something, say so.
- Help students understand rather than just memorize.
"""

# ==========================================
# 3. GROQ API CONNECTION
# ==========================================

def get_groq_client():
    """Create a Groq client using Streamlit secrets."""
    try:
        api_key = st.secrets["GROQ_API_KEY"]

        if not api_key:
            return None

        return Groq(api_key=api_key)

    except (KeyError, FileNotFoundError):
        return None


def generate_response(messages):
    """Send messages to Groq and return the AI response."""
    client = get_groq_client()

    if client is None:
        return (
            "ERROR: Groq API key is missing. Add GROQ_API_KEY "
            "to .streamlit/secrets.toml locally or to the app's "
            "Secrets settings after deployment."
        )

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=0.5,
        )
        return response.choices[0].message.content or "The AI returned an empty response."

    except Exception as error:
        return f"ERROR: The Groq request failed: {error}"


def ask_ai(prompt):
    """Send a one-time prompt with the study companion instructions."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    return generate_response(messages)


# ==========================================
# 4. INITIALIZE SESSION STATE
# ==========================================

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# ==========================================
# 5. APPLICATION HEADER
# ==========================================

st.title("📚 AI Study Companion")
st.write(
    "Your personal AI learning assistant. "
    "Understand concepts, summarize notes, and prepare for exams."
)
st.divider()


# ==========================================
# 6. SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("📖 Study Tools")

page = st.sidebar.radio(
    "Choose a feature:",
    [
        "AI Chat Assistant",
        "Topic Summarizer",
        "MCQ Generator",
        "Concept Explainer",
        "Short Question Generator",
    ],
)

st.sidebar.divider()
st.sidebar.info(
    "💡 Tip: Provide clear topics or study material "
    "to get more useful responses."
)
st.sidebar.caption("Powered by Groq API")


# ==========================================
# 7. AI CHAT ASSISTANT
# ==========================================

if page == "AI Chat Assistant":
    st.header("💬 AI Chat Assistant")
    st.write("Ask academic questions and discuss different subjects with AI.")

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_input = st.chat_input("Ask your study question...")

    if user_input:
        st.session_state.chat_history.append(
            {"role": "user", "content": user_input}
        )

        with st.chat_message("user"):
            st.markdown(user_input)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        messages.extend(st.session_state.chat_history)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = generate_response(messages)

            if answer.startswith("ERROR:"):
                st.error(answer)
                # Remove the failed user message so it is not resent
                # as part of the next conversation request.
                st.session_state.chat_history.pop()
            else:
                st.markdown(answer)
                st.session_state.chat_history.append(
                    {"role": "assistant", "content": answer}
                )

    if st.button("🗑️ Clear Conversation"):
        st.session_state.chat_history = []
        st.rerun()


# ==========================================
# 8. TOPIC SUMMARIZER
# ==========================================

elif page == "Topic Summarizer":
    st.header("📝 Topic Summarizer")
    st.write("Paste your study material and let AI convert it into easy revision notes.")

    study_material = st.text_area(
        "Paste your study material here:",
        height=250,
        placeholder="Enter your notes or study material...",
    )

    if st.button("Generate Summary"):
        if not study_material.strip():
            st.warning("Please enter some study material.")
        else:
            prompt = f"""
Summarize the following study material.

Requirements:
1. Use simple and understandable language.
2. Include the main ideas.
3. Highlight important points.
4. Use headings and bullet points.
5. Do not remove essential information.

Study Material:
{study_material}
"""
            with st.spinner("Generating your summary..."):
                answer = ask_ai(prompt)

            if answer.startswith("ERROR:"):
                st.error(answer)
            else:
                st.subheader("Your Summary")
                st.markdown(answer)


# ==========================================
# 9. MCQ GENERATOR
# ==========================================

elif page == "MCQ Generator":
    st.header("❓ MCQ Generator")
    st.write("Generate multiple-choice questions for your exam preparation.")

    topic = st.text_input(
        "Enter a topic:",
        placeholder="Example: Data Structures",
    )

    number_of_questions = st.slider(
        "Number of questions:",
        min_value=1,
        max_value=20,
        value=5,
    )

    mcq_material = st.text_area(
        "Study material (optional):",
        height=180,
        placeholder="Paste your study material here...",
    )

    if st.button("Generate MCQs"):
        if not topic.strip() and not mcq_material.strip():
            st.warning("Please enter a topic or study material.")
        else:
            prompt = f"""
Generate {number_of_questions} multiple-choice questions for student exam preparation.

Topic:
{topic if topic.strip() else "Based on the supplied material"}

Study Material:
{mcq_material if mcq_material.strip() else "No additional material supplied."}

Requirements:
1. Each question must have exactly four options.
2. Label options A, B, C and D.
3. Clearly identify the correct answer.
4. Give a short explanation for each answer.
5. Use a mixture of conceptual and factual questions.
6. Avoid repeating questions.

Format the response clearly using headings.
"""
            with st.spinner("Preparing your MCQs..."):
                answer = ask_ai(prompt)

            if answer.startswith("ERROR:"):
                st.error(answer)
            else:
                st.subheader("Your Practice Questions")
                st.markdown(answer)


# ==========================================
# 10. CONCEPT EXPLAINER
# ==========================================

elif page == "Concept Explainer":
    st.header("🧠 Concept Explainer")
    st.write("Having difficulty understanding a concept? Let AI explain it step by step.")

    concept = st.text_input(
        "Enter the concept:",
        placeholder="Example: Object-Oriented Programming",
    )

    explanation_level = st.selectbox(
        "Choose explanation level:",
        ["Beginner", "Intermediate", "Detailed"],
    )

    if st.button("Explain Concept"):
        if not concept.strip():
            st.warning("Please enter a concept.")
        else:
            prompt = f"""
Explain the following academic concept:

Concept: {concept}
Explanation Level: {explanation_level}

Requirements:
1. Start with a simple definition.
2. Explain how it works.
3. Break it into smaller steps.
4. Give practical examples.
5. Explain its importance and applications.
6. Include a short recap at the end.

Make the explanation suitable for a student.
"""
            with st.spinner("Explaining the concept..."):
                answer = ask_ai(prompt)

            if answer.startswith("ERROR:"):
                st.error(answer)
            else:
                st.subheader("Concept Explanation")
                st.markdown(answer)


# ==========================================
# 11. SHORT QUESTION GENERATOR
# ==========================================

elif page == "Short Question Generator":
    st.header("📋 Short Question Generator")
    st.write("Generate important short questions with answers from your study material.")

    question_material = st.text_area(
        "Paste your study material:",
        height=250,
        placeholder="Enter your notes or chapter content...",
    )

    number_of_short_questions = st.slider(
        "Number of questions:",
        min_value=1,
        max_value=20,
        value=5,
    )

    if st.button("Generate Short Questions"):
        if not question_material.strip():
            st.warning("Please enter some study material.")
        else:
            prompt = f"""
Generate {number_of_short_questions} important short-answer questions
from the following study material.

Requirements:
1. Questions should cover important concepts.
2. Provide a clear answer to each question.
3. Keep answers concise and exam-friendly.
4. Use simple language.
5. Avoid duplicate questions.
6. Do not introduce unrelated topics.

Study Material:
{question_material}
"""
            with st.spinner("Generating short questions..."):
                answer = ask_ai(prompt)

            if answer.startswith("ERROR:"):
                st.error(answer)
            else:
                st.subheader("Your Revision Questions")
                st.markdown(answer)


# ==========================================
# 12. FOOTER
# ==========================================

st.divider()
st.caption("AI Study Companion | Built with Python, Streamlit and Groq API")
