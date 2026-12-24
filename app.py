import streamlit as st
import pandas as pd
import json
import re
import io
from pathlib import Path
from openai import OpenAI

st.set_page_config(page_title="AI Personal Tutor", page_icon="🎓", layout="wide")

st.title("🎓 AI Personal Tutor")
st.caption("Your personal AI-powered learning companion | Learn • Practice • Improve")

# ---------------- SESSION ----------------
for key, default in {
    "chat": [],
    "quiz": [],
    "quiz_score": None,
    "flashcards": "",
    "study_plan": "",
    "history": []
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ---------------- AI SETTINGS ----------------
st.sidebar.title("⚙️ AI Settings")
provider = st.sidebar.selectbox(
    "AI Provider",
    ["Gemini", "Groq", "OpenAI", "OpenRouter", "DeepSeek", "Mistral", "Custom OpenAI-compatible"]
)

defaults = {
    "Gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.5-flash-lite"),
    "Groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "OpenAI": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "OpenRouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
    "DeepSeek": ("https://api.deepseek.com", "deepseek-chat"),
    "Mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
    "Custom OpenAI-compatible": ("", "")
}

default_url, default_model = defaults[provider]
base_url = st.sidebar.text_input("API Base URL", value=default_url)
model = st.sidebar.text_input("Model name", value=default_model)
api_key = st.sidebar.text_input("Your API Key", type="password")
language = st.sidebar.selectbox("Explanation language", ["Hindi", "English", "Hinglish"])
level = st.sidebar.selectbox("Learning level", ["Beginner", "School", "College", "University", "Advanced"])

st.sidebar.caption("Your API key is used for this session only. Never share or commit it.")

def ask_ai(prompt, system=None):
    if not api_key:
        return "Please enter your API key in the sidebar first."
    try:
        client = OpenAI(api_key=api_key, base_url=base_url or None, timeout=60)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": system or (
                        "You are a friendly, accurate and patient personal tutor. "
                        f"Explain in {language}. Student level: {level}. "
                        "Use simple language, examples, headings and step-by-step explanations."
                    )
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.6
        )
        return response.choices[0].message.content or "No response received."
    except Exception as e:
        return f"AI request failed: {e}"

def parse_json(text):
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"\{.*\}|\[.*\]", text, re.S)
        if match:
            try:
                return json.loads(match.group())
            except Exception:
                pass
    return None

# ---------------- DASHBOARD ----------------
tabs = st.tabs([
    "🏠 Dashboard",
    "📚 AI Tutor",
    "📝 PDF Notes",
    "🎯 MCQ Quiz",
    "🃏 Flashcards",
    "📅 Study Planner",
    "💬 Chat History"
])

with tabs[0]:
    st.subheader("Your Learning Dashboard")
    a, b, c = st.columns(3)
    a.metric("Chat messages", len(st.session_state.chat))
    b.metric("Quiz questions", len(st.session_state.quiz))
    c.metric("Quiz score", st.session_state.quiz_score if st.session_state.quiz_score is not None else "Not attempted")
    st.divider()
    st.markdown("### What can your AI Tutor do?")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        - Explain any subject or topic
        - Create chapter-wise notes
        - Generate MCQ practice tests
        - Check your quiz answers
        """)
    with col2:
        st.markdown("""
        - Summarize PDF study material
        - Create revision flashcards
        - Build a study timetable
        - Explain in Hindi, English or Hinglish
        """)
    st.info("Select your AI provider and enter your own API key in the sidebar to start.")

# ---------------- AI TUTOR ----------------
with tabs[1]:
    st.subheader("📚 Learn Any Topic")
    subject = st.text_input("Subject", placeholder="e.g. Java, Physics, Blockchain")
    topic = st.text_input("Topic", placeholder="e.g. OOP, Newton's Laws, Smart Contracts")
    task = st.selectbox("What do you want to learn?", [
        "Explain topic from basics",
        "Detailed notes",
        "Step-by-step examples",
        "Important exam questions",
        "Short revision notes",
        "Advantages and disadvantages",
        "Real-world applications"
    ])
    extra = st.text_area("Additional instructions (optional)")
    if st.button("Teach Me 🚀", type="primary"):
        if subject.strip() and topic.strip():
            prompt = f"""
            Subject: {subject}
            Topic: {topic}
            Learning request: {task}
            Additional instructions: {extra}
            Teach this topic at the selected student level.
            Explain clearly with examples and a short recap.
            """
            with st.spinner("Your tutor is preparing the lesson..."):
                answer = ask_ai(prompt)
            st.markdown("### Your Lesson")
            st.markdown(answer)
            st.session_state.history.append({"Type": task, "Subject": subject, "Topic": topic, "Output": answer})
        else:
            st.warning("Please enter both subject and topic.")

    st.divider()
    st.subheader("Ask a follow-up question")
    followup = st.text_area("Your question", key="tutor_followup")
    if st.button("Ask Tutor"):
        if followup.strip():
            with st.spinner("Thinking..."):
                answer = ask_ai(followup)
            st.markdown(answer)
            st.session_state.history.append({"Type": "Question", "Subject": "", "Topic": followup, "Output": answer})

# ---------------- PDF NOTES ----------------
with tabs[2]:
    st.subheader("📝 PDF Notes Assistant")
    uploaded = st.file_uploader("Upload your study PDF", type=["pdf"])
    if uploaded:
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(uploaded.getvalue()))
            pages = [(page.extract_text() or "") for page in reader.pages]
            document_text = "\n".join(pages)
            st.success(f"PDF loaded: {len(reader.pages)} pages")
            st.caption(f"Extracted text: {len(document_text)} characters")

            if not document_text.strip():
                st.warning("No selectable text found. This PDF may be scanned or image-based.")

            pdf_task = st.selectbox("Choose PDF action", [
                "Summarize the PDF",
                "Create detailed study notes",
                "Extract important questions",
                "Explain difficult concepts",
                "Create exam revision notes"
            ])
            if st.button("Analyze PDF"):
                if document_text.strip():
                    with st.spinner("Reading your notes..."):
                        result = ask_ai(
                            f"Task: {pdf_task}\n\nStudy material:\n{document_text[:45000]}"
                        )
                    st.markdown(result)
                    st.download_button(
                        "Download generated notes",
                        result,
                        file_name="AI_Study_Notes.md",
                        mime="text/markdown"
                    )
                else:
                    st.warning("This PDF has no extractable text.")
        except Exception as e:
            st.error(f"Could not read PDF: {e}")

# ---------------- MCQ QUIZ ----------------
with tabs[3]:
    st.subheader("🎯 AI MCQ Generator")
    quiz_subject = st.text_input("Quiz subject", key="quiz_subject")
    quiz_topic = st.text_input("Quiz topic", key="quiz_topic")
    count = st.slider("Number of questions", 5, 20, 10)

    if st.button("Generate MCQ Test"):
        if quiz_subject.strip() and quiz_topic.strip():
            prompt = f"""
            Create exactly {count} multiple choice questions about {quiz_topic} in {quiz_subject}.
            Return ONLY valid JSON in this format:
            {{
              "questions": [
                {{
                  "question": "Question text",
                  "options": ["Option A", "Option B", "Option C", "Option D"],
                  "answer": 0,
                  "explanation": "Short explanation"
                }}
              ]
            }}
            The answer must be the zero-based index of the correct option.
            Make questions appropriate for {level} level.
            """
            with st.spinner("Generating your test..."):
                result = ask_ai(prompt, "You are an MCQ exam generator. Return valid JSON only.")
            parsed = parse_json(result)
            if parsed and isinstance(parsed, dict) and isinstance(parsed.get("questions"), list):
                st.session_state.quiz = parsed["questions"]
                st.session_state.quiz_score = None
                st.success(f"{len(st.session_state.quiz)} questions generated!")
            else:
                st.error("Could not read quiz format. Please try generating again.")
                st.code(result)
        else:
            st.warning("Enter subject and topic.")

    if st.session_state.quiz:
        st.divider()
        st.markdown("### Your Test")
        with st.form("quiz_form"):
            answers = []
            for i, q in enumerate(st.session_state.quiz):
                st.markdown(f"**Q{i+1}. {q.get('question', 'Question')}**")
                options = q.get("options", [])
                if len(options) >= 2:
                    answer = st.radio("Select answer", options, key=f"quiz_{i}")
                    answers.append((answer, options, q))
                else:
                    st.warning("Invalid question options.")
            submitted = st.form_submit_button("Submit Test", type="primary")
            if submitted:
                score = 0
                for answer, options, q in answers:
                    correct = q.get("answer", 0)
                    if isinstance(correct, int) and 0 <= correct < len(options):
                        if answer == options[correct]:
                            score += 1
                st.session_state.quiz_score = f"{score}/{len(answers)}"
                st.session_state.quiz_answers = answers

        if st.session_state.quiz_score is not None:
            st.success(f"Your score: {st.session_state.quiz_score}")
            for i, (answer, options, q) in enumerate(st.session_state.get("quiz_answers", [])):
                correct_index = q.get("answer", 0)
                if isinstance(correct_index, int) and 0 <= correct_index < len(options):
                    correct_answer = options[correct_index]
                    st.markdown(f"**Q{i+1}:** {'✅ Correct' if answer == correct_answer else '❌ Incorrect'}")
                    st.write(f"Correct answer: {correct_answer}")
                    st.caption(q.get("explanation", ""))

# ---------------- FLASHCARDS ----------------
with tabs[4]:
    st.subheader("🃏 Smart Flashcard Generator")
    flash_subject = st.text_input("Subject", key="flash_subject")
    flash_topic = st.text_input("Topic", key="flash_topic")
    flash_count = st.slider("Number of flashcards", 5, 20, 10)
    if st.button("Create Flashcards"):
        if flash_subject.strip() and flash_topic.strip():
            prompt = f"""
            Create {flash_count} useful revision flashcards for {flash_subject}: {flash_topic}.
            Format each as:
            ### Card 1
            **Question:** ...
            **Answer:** ...
            Keep answers short, accurate and useful for exams.
            """
            with st.spinner("Creating flashcards..."):
                st.session_state.flashcards = ask_ai(prompt)
        else:
            st.warning("Enter subject and topic.")
    if st.session_state.flashcards:
        st.markdown(st.session_state.flashcards)
        st.download_button("Download Flashcards", st.session_state.flashcards, file_name="flashcards.md")

# ---------------- STUDY PLANNER ----------------
with tabs[5]:
    st.subheader("📅 Personal Study Planner")
    plan_subjects = st.text_area("Subjects and topics to study", placeholder="Java: OOP, Exceptions\nBlockchain: Consensus, Mining")
    hours = st.slider("Available study hours per day", 1, 12, 3)
    days = st.slider("Plan duration (days)", 1, 30, 7)
    exam_date = st.date_input("Exam date (optional)")
    if st.button("Generate Study Plan"):
        if plan_subjects.strip():
            prompt = f"""
            Create a realistic {days}-day study plan for these subjects:
            {plan_subjects}
            Available time each day: {hours} hours.
            Exam date: {exam_date}.
            Include daily topics, breaks, practice, revision and mock tests.
            Use a clear day-wise table.
            """
            with st.spinner("Building your timetable..."):
                st.session_state.study_plan = ask_ai(prompt)
        else:
            st.warning("Enter at least one subject.")
    if st.session_state.study_plan:
        st.markdown(st.session_state.study_plan)
        st.download_button("Download Study Plan", st.session_state.study_plan, file_name="study_plan.md")

# ---------------- HISTORY ----------------
with tabs[6]:
    st.subheader("💬 Learning History")
    if st.session_state.history:
        df = pd.DataFrame(st.session_state.history)
        st.dataframe(df[["Type", "Subject", "Topic"]], use_container_width=True)
        for i, item in enumerate(reversed(st.session_state.history)):
            with st.expander(f"{item['Type']} — {item['Topic']}"):
                st.markdown(item["Output"])
        st.download_button("Export History CSV", df.to_csv(index=False).encode("utf-8-sig"), "learning_history.csv", "text/csv")
        if st.button("Clear Learning History"):
            st.session_state.history = []
            st.rerun()
    else:
        st.info("Your learning history will appear here.")

st.divider()
st.caption("AI-generated lessons and answers can contain mistakes. Verify important academic information with your textbooks and teachers.")
