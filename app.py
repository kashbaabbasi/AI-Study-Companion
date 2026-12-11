import streamlit as st
from groq import Groq
from pypdf import PdfReader
from docx import Document
from io import BytesIO

st.set_page_config(page_title="StudySpace | AI Study Companion", page_icon="📚", layout="wide")

MODEL_NAME = "openai/gpt-oss-20b"
MAX_FILE_MB = 10
MAX_CHARS = 45000
SYSTEM_PROMPT = """You are StudySpace, a careful AI study companion. Explain academic topics in clear, student-friendly language. Use headings, examples, and steps. Prioritize uploaded notes when relevant. Never invent details from notes; say when information is not present. Help students understand rather than memorize."""

# Colourful gradient theme and card styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {
 background: radial-gradient(ellipse at 8% 5%,rgba(191,177,255,.48),transparent 32%),
 radial-gradient(ellipse at 92% 12%,rgba(255,190,220,.45),transparent 30%),
 radial-gradient(ellipse at 78% 92%,rgba(147,225,226,.38),transparent 32%),
 linear-gradient(135deg,#f7f5ff 0%,#fff8fc 48%,#f1fbfc 100%);
 color:#20213d;
}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#27234f,#51418a 60%,#315b70);}
[data-testid="stSidebar"] * {color:#f8f6ff !important;}
[data-testid="stSidebar"] [data-testid="stFileUploader"] {background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.24);border-radius:16px;padding:9px;}
.hero {padding:30px 34px;border-radius:26px;background:linear-gradient(115deg,#5141a5,#7958d9 48%,#d66cae);color:white;box-shadow:0 16px 42px rgba(86,65,158,.22);margin:4px 0 24px;}
.hero h1 {font-family:Manrope,sans-serif;font-size:clamp(2rem,4vw,3rem);line-height:1.1;color:white;margin:0 0 10px;font-weight:800;}
.hero p {color:rgba(255,255,255,.9);font-size:1.04rem;margin:0;}
.eyebrow {text-transform:uppercase;letter-spacing:.15em;font-size:.72rem;font-weight:800;color:rgba(255,255,255,.78);margin-bottom:12px;}
.kicker {color:#7657c9;text-transform:uppercase;letter-spacing:.13em;font-size:.72rem;font-weight:800;}
.feature {background:rgba(255,255,255,.82);border:1px solid white;border-radius:20px;padding:20px;box-shadow:0 9px 28px rgba(49,48,91,.08);min-height:125px;margin-bottom:13px;}
.feature h3 {font-family:Manrope,sans-serif;color:#28234d;font-size:1.08rem;margin:0 0 7px;}
.feature p {color:#68718a;font-size:.92rem;margin:0;line-height:1.5;}
.note-banner {background:linear-gradient(100deg,rgba(111,88,218,.13),rgba(218,111,174,.14));border:1px solid rgba(125,99,209,.2);border-radius:16px;padding:13px 16px;color:#39345e;margin:12px 0 20px;}
div.stButton>button {background:linear-gradient(100deg,#6953d5,#bd68b5);color:white;border:0;border-radius:12px;padding:.62rem 1.1rem;font-weight:700;box-shadow:0 7px 18px rgba(111,81,194,.2);}
div.stButton>button:hover {color:white;border:0;transform:translateY(-1px);}
div[data-testid="stTextArea"] textarea,div[data-testid="stTextInput"] input {background:rgba(255,255,255,.86);border-radius:12px;}
[data-testid="stChatMessage"] {background:rgba(255,255,255,.76);border:1px solid white;border-radius:16px;padding:12px;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

def client():
    try:
        key = st.secrets.get("GROQ_API_KEY", "")
        return Groq(api_key=key) if key else None
    except (KeyError, FileNotFoundError):
        return None

def call_ai(messages):
    c = client()
    if c is None:
        return "ERROR: Groq API key is missing. Add GROQ_API_KEY in your Streamlit app's Settings → Secrets."
    try:
        r = c.chat.completions.create(model=MODEL_NAME, messages=messages, temperature=0.5)
        return r.choices[0].message.content or "The AI returned an empty response."
    except Exception as e:
        return f"ERROR: The Groq request failed: {e}"

def ask_ai(prompt, notes=""):
    system = SYSTEM_PROMPT
    if notes.strip():
        system += "\n\nUploaded study notes (use as primary source):\n" + notes[:MAX_CHARS]
    return call_ai([{"role":"system","content":system},{"role":"user","content":prompt}])

def extract_file(f):
    raw = f.getvalue()
    if len(raw) > MAX_FILE_MB * 1024 * 1024:
        raise ValueError(f"Please upload a file smaller than {MAX_FILE_MB} MB.")
    name = f.name.lower()
    if name.endswith(".pdf"):
        text = "\n\n".join(p.extract_text() or "" for p in PdfReader(BytesIO(raw)).pages)
        if not text.strip():
            raise ValueError("No selectable text found. Scanned/image-only PDFs are not supported yet.")
        return text
    if name.endswith(".docx"):
        return "\n".join(p.text for p in Document(BytesIO(raw)).paragraphs if p.text.strip())
    if name.endswith(".txt"):
        return raw.decode("utf-8-sig", errors="replace")
    raise ValueError("Please upload a PDF, DOCX, or TXT file.")

def show_answer(answer, heading):
    if answer.startswith("ERROR:"):
        st.error(answer)
    else:
        st.markdown(f"### {heading}")
        st.markdown(answer)

for key, default in {
    "chat_history": [], "notes_text": "", "notes_name": "",
    "notes_signature": None
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# Sidebar navigation and central notes uploader
st.sidebar.markdown("## ✦ StudySpace")
st.sidebar.caption("Your personal learning corner")
page = st.sidebar.radio("YOUR STUDY TOOLS", [
    "Home", "AI Chat Assistant", "Topic Summarizer", "MCQ Generator",
    "Concept Explainer", "Short Question Generator"
])
st.sidebar.markdown("---")
st.sidebar.markdown("### 📎 Your Notes")
st.sidebar.caption("Upload once, then use your notes across the study tools.")
file = st.sidebar.file_uploader("Choose your notes", type=["pdf","docx","txt"],
                                help="Maximum 10 MB. Text-based PDFs only.")
if file is not None:
    signature = f"{file.name}:{file.size}"
    if signature != st.session_state.notes_signature:
        try:
            extracted = extract_file(file)
            if not extracted.strip():
                st.sidebar.warning("No readable text found in this file.")
            else:
                st.session_state.notes_text = extracted[:MAX_CHARS]
                st.session_state.notes_name = file.name
                st.session_state.notes_signature = signature
                if len(extracted) > MAX_CHARS:
                    st.sidebar.warning(f"Only the first {MAX_CHARS:,} characters will be used.")
                st.sidebar.success("Notes uploaded and ready!")
        except Exception as e:
            st.sidebar.error(str(e))
if st.session_state.notes_text:
    st.sidebar.success(f"Loaded: {st.session_state.notes_name}")
    st.sidebar.caption(f"{len(st.session_state.notes_text):,} characters extracted")
    if st.sidebar.button("Remove uploaded notes", use_container_width=True):
        st.session_state.notes_text = ""
        st.session_state.notes_name = ""
        st.session_state.notes_signature = None
        st.rerun()
else:
    st.sidebar.info("No notes uploaded yet.")
st.sidebar.markdown("---")
st.sidebar.caption("Powered by Streamlit + Groq")

st.markdown("""
<div class="hero">
 <div class="eyebrow">LEARN • UNDERSTAND • REVISE</div>
 <h1>Make studying feel lighter. ✨</h1>
 <p>Your AI-powered study space for clearer explanations, smarter notes, and focused exam preparation.</p>
</div>
""", unsafe_allow_html=True)

if st.session_state.notes_text:
    st.markdown(f'<div class="note-banner">📚 <b>Notes ready:</b> {st.session_state.notes_name} · Available across your study tools.</div>', unsafe_allow_html=True)

def combined_material(extra=""):
    pieces = [st.session_state.notes_text.strip(), extra.strip()]
    return "\n\n".join(x for x in pieces if x)

if page == "Home":
    st.markdown('<div class="kicker">YOUR WORKSPACE</div>', unsafe_allow_html=True)
    st.subheader("What would you like to work on today?")
    st.markdown('<div class="feature"><h3>📎 Start with your notes</h3><p>Use the uploader in the left sidebar to add a PDF, Word document, or text file. Your notes will be available to the study tools.</p></div>', unsafe_allow_html=True)
    a,b = st.columns(2)
    with a:
        st.markdown("""
        <div class="feature"><h3>💬 AI Chat Assistant</h3><p>Ask questions and clear up confusion using your notes.</p></div>
        <div class="feature"><h3>❓ MCQ Generator</h3><p>Turn study material into multiple-choice practice questions.</p></div>
        <div class="feature"><h3>📋 Short Questions</h3><p>Create concise exam-style questions with answers.</p></div>
        """, unsafe_allow_html=True)
    with b:
        st.markdown("""
        <div class="feature"><h3>📝 Topic Summarizer</h3><p>Convert lengthy notes into structured revision summaries.</p></div>
        <div class="feature"><h3>🧠 Concept Explainer</h3><p>Understand difficult concepts with simple explanations and examples.</p></div>
        <div class="feature"><h3>🌱 Study smarter</h3><p>Use your own material without repeatedly copying and pasting it.</p></div>
        """, unsafe_allow_html=True)
    st.caption("Choose a tool from the left sidebar to begin.")

elif page == "AI Chat Assistant":
    st.subheader("💬 AI Chat Assistant")
    st.write("Ask naturally. When notes are uploaded, the assistant can refer to them.")
    for m in st.session_state.chat_history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    prompt = st.chat_input("Ask a question about your subject or notes...")
    if prompt:
        st.session_state.chat_history.append({"role":"user","content":prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        system = SYSTEM_PROMPT
        if st.session_state.notes_text:
            system += "\n\nUploaded notes:\n" + st.session_state.notes_text[:MAX_CHARS]
        messages = [{"role":"system","content":system}] + st.session_state.chat_history
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = call_ai(messages)
            if answer.startswith("ERROR:"):
                st.error(answer)
                st.session_state.chat_history.pop()
            else:
                st.markdown(answer)
                st.session_state.chat_history.append({"role":"assistant","content":answer})
    if st.button("Clear conversation"):
        st.session_state.chat_history = []
        st.rerun()

elif page == "Topic Summarizer":
    st.subheader("📝 Topic Summarizer")
    st.write("Summarize your uploaded notes or add extra text below.")
    extra = st.text_area("Extra material (optional)", height=140)
    material = combined_material(extra)
    if st.button("✨ Generate summary"):
        if not material:
            st.warning("Upload notes in the sidebar or paste material first.")
        else:
            prompt = f"Summarize this study material in simple language. Use headings and bullet points, include main ideas, key definitions and important facts, and preserve essential information. Do not invent unsupported facts.\n\n{material}"
            with st.spinner("Organizing your notes..."):
                answer = ask_ai(prompt)
            show_answer(answer, "Your Study Summary")

elif page == "MCQ Generator":
    st.subheader("❓ MCQ Generator")
    topic = st.text_input("Topic (optional if notes are uploaded)", placeholder="e.g. Data Structures")
    count = st.slider("Number of questions", 1, 20, 5)
    extra = st.text_area("Additional material (optional)", height=120)
    material = combined_material(extra)
    if st.button("✨ Generate MCQs"):
        if not topic.strip() and not material:
            st.warning("Enter a topic or upload/paste study material.")
        else:
            prompt = f"""Generate {count} exam-practice MCQs.
Topic: {topic or "Use supplied study material"}
Study material:
{material or "No notes supplied."}
Give exactly four options (A-D) for each question, identify the correct answer,
and explain briefly why it is correct. Prioritize the supplied notes and avoid duplicates."""
            with st.spinner("Creating your practice questions..."):
                answer = ask_ai(prompt)
            show_answer(answer, "Your Practice Quiz")

elif page == "Concept Explainer":
    st.subheader("🧠 Concept Explainer")
    concept = st.text_input("What concept should we explain?", placeholder="e.g. Hashing in Data Structures")
    level = st.selectbox("Explanation level", ["Beginner","Intermediate","Detailed"])
    extra = st.text_area("Extra context (optional)", height=100)
    material = combined_material(extra)
    if st.button("✨ Explain this concept"):
        if not concept.strip():
            st.warning("Please enter a concept.")
        else:
            prompt = f"""Explain {concept} at a {level.lower()} level. Give a simple definition,
step-by-step explanation, practical example, applications, and short recap.
Prioritize uploaded notes when relevant. Additional context:\n{material or "None"}"""
            with st.spinner("Preparing a clear explanation..."):
                answer = ask_ai(prompt, notes=material)
            show_answer(answer, "Concept Explained")

elif page == "Short Question Generator":
    st.subheader("📋 Short Question Generator")
    extra = st.text_area("Additional material (optional)", height=130)
    count = st.slider("Number of short questions", 1, 20, 5)
    material = combined_material(extra)
    if st.button("✨ Generate short questions"):
        if not material:
            st.warning("Upload notes in the sidebar or paste material first.")
        else:
            prompt = f"""Generate {count} important short-answer questions from this material.
Give a concise, exam-friendly answer to each. Cover different key concepts,
avoid duplicates, and do not introduce unrelated topics.\n\n{material}"""
            with st.spinner("Preparing your revision questions..."):
                answer = ask_ai(prompt)
            show_answer(answer, "Your Revision Questions")

st.markdown("---")
st.markdown('<p style="text-align:center;color:#747b94;font-size:.85rem;">StudySpace · Built for curious minds ✦</p>', unsafe_allow_html=True)
