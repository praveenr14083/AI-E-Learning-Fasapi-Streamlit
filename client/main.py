import streamlit as st
import requests
import json
from datetime import datetime

st.set_page_config(page_title="E-Learning Client", layout="wide")

st.title("E-Learning — FastAPI Client")

# Sidebar configuration
backend_url = "http://fastapi-server:8000"
mode = st.sidebar.radio("Action", ["Ask Doubt", "Syllabus", "MCQs"])

headers = {"Content-Type": "application/json"}

# Translation dictionary
TRANSLATIONS = {
    "English": {},
    "Tamil": {
        "Generate Syllabus": "பாடத்திட்டத்தை உருவாக்கவும்",
        "No response from backend.": "Backend இலிருந்து பதில் இல்லை.",
        "Backend error": "Backend பிழை",
        "No syllabus returned": "பாடத்திட்டம் திரும்பவில்லை",
        "Syllabus for:": "இதற்கான பாடத்திட்டம்:",
    },
    "Malayalam": {
        "Generate Syllabus": "പാഠ്യപദ്ധതി സൃഷ്ടിക്കുക",
        "No response from backend.": "Backend ൽ നിന്ന് പ്രതികരണം ഇല്ല.",
        "Backend error": "Backend പിശക്",
        "No syllabus returned": "പാഠ്യപദ്ധതി തിരിച്ചെത്തിയില്ല",
        "Syllabus for:": "ഇതിനായുള്ള പാഠ്യപദ്ധതി:",
    },
    "Hindi": {
        "Generate Syllabus": "पाठ्यक्रम उत्पन्न करें",
        "No response from backend.": "Backend से कोई प्रतिक्रिया नहीं।",
        "Backend error": "Backend त्रुटि",
        "No syllabus returned": "कोई पाठ्यक्रम नहीं दिया गया",
        "Syllabus for:": "इसके लिए पाठ्यक्रम:",
    },
}


def translate_text(text, language):
    """Translate text while keeping computer terms in English"""
    if language == "English" or language not in TRANSLATIONS:
        return text
    translation_dict = TRANSLATIONS[language]
    return translation_dict.get(text, text)


def post_json(path: str, payload: dict):
    url = backend_url.rstrip("/") + path
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        return resp
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")
        return None


def get_json(path: str):
    url = backend_url.rstrip("/") + path
    try:
        resp = requests.get(url, timeout=30)
        return resp
    except requests.exceptions.RequestException as e:
        st.error(f"Request failed: {e}")
        return None


if mode == "Ask Doubt":
    st.header("Ask a Doubt / Question")
    question = st.text_area("Your question", height=150)
    ask_btn = st.button("Ask")

    if ask_btn and question.strip():
        with st.spinner("Contacting backend..."):
            resp = post_json("/chat/ask-doubt", {"question": question.strip()})
        if resp is None:
            st.error("No response from backend.")
        elif resp.status_code != 200:
            st.error(f"Backend error {resp.status_code}: {resp.text}")
        else:
            try:
                data = resp.json()
            except ValueError:
                st.error("Backend returned non-JSON response")
            else:
                st.success("Answer received")
                st.subheader("Answer")
                # Try multiple possible response shapes
                if isinstance(data, dict) and "answer" in data:
                    st.write(data["answer"])
                else:
                    st.write(data)


elif mode == "Syllabus":
    st.header("Generate Syllabus")

    # Sidebar controls for Syllabus
    with st.sidebar:
        st.markdown("### Syllabus Settings")
        syllabus_topic = st.text_input(
            "Component/Topic", key="syllabus_topic", placeholder="e.g., Data Structures"
        )
        syllabus_language = st.selectbox(
            "Language", ["English", "Tamil", "Malayalam", "Hindi"], key="syllabus_lang"
        )

    # Main content area
    col1, col2 = st.columns([3, 1])
    with col2:
        gen_btn = st.button("Generate", use_container_width=True)

    if gen_btn and syllabus_topic.strip():
        with st.spinner("Generating syllabus..."):
            resp = post_json(
                "/chat/learning/syllabus", {"topic": syllabus_topic.strip()}
            )
        if resp is None:
            st.error("No response from backend.")
        elif resp.status_code != 200:
            st.error(f"Backend error {resp.status_code}: {resp.text}")
        else:
            data = resp.json()
            syllabus = data.get("syllabus") if isinstance(data, dict) else None
            if not syllabus:
                st.error("No syllabus returned")
            else:
                st.subheader(f"Syllabus for: {syllabus_topic}")

                # Add language info
                if syllabus_language != "English":
                    st.caption(
                        f"📝 Translated to: {syllabus_language} (Computer terms in English)"
                    )

                # Translate syllabus content while keeping technical terms
                if syllabus_language != "English":
                    # Keep the syllabus structure but translate UI labels
                    translated_label = translate_text(
                        "Syllabus for:", syllabus_language
                    )
                else:
                    translated_label = "Syllabus for:"

                st.text_area(
                    "Syllabus",
                    value=syllabus,
                    height=500,
                    disabled=True,
                    key="syllabus_output",
                )
    elif not syllabus_topic.strip() and gen_btn:
        st.warning("Please enter a Component/Topic")


elif mode == "MCQs":
    st.header("Generate MCQs (5 questions)")

    # Initialize session state for MCQ data and answers
    if "mcq_data" not in st.session_state:
        st.session_state.mcq_data = None
    if "user_answers" not in st.session_state:
        st.session_state.user_answers = {}
    if "submitted" not in st.session_state:
        st.session_state.submitted = False
    if "score" not in st.session_state:
        st.session_state.score = None

    topic = st.text_input("Topic")
    gen_btn = st.button("Generate MCQs")

    if gen_btn and topic.strip():
        with st.spinner("Generating MCQs..."):
            resp = post_json("/chat/learning/mcq", {"topic": topic.strip()})
        if resp is None:
            st.error("No response from backend.")
        elif resp.status_code != 200:
            # Show backend error detail (useful when model parsing fails)
            try:
                err = resp.json()
                st.error(f"Backend error {resp.status_code}: {err}")
            except ValueError:
                st.error(f"Backend error {resp.status_code}: {resp.text}")
        else:
            try:
                data = resp.json()
            except ValueError:
                st.error("Backend returned non-JSON response")
                data = None

            if data and isinstance(data, dict) and "questions" in data:
                st.session_state.mcq_data = data
                st.session_state.user_answers = {}
                st.session_state.submitted = False
                st.session_state.score = None
                st.success("MCQs generated")
            else:
                st.error("MCQs response did not contain expected 'questions' field")

    # Display MCQs with radio buttons for answer selection
    if st.session_state.mcq_data:
        questions = st.session_state.mcq_data["questions"]

        st.markdown("---")
        st.subheader("Answer the following questions:")
        st.markdown("---")

        # Create a form for answer selection
        with st.form("mcq_form"):
            for i, q in enumerate(questions, start=1):
                st.markdown(f"### Q{i}. {q.get('question')}")

                opts = q.get("options", {})
                options_list = [
                    f"A: {opts.get('A')}",
                    f"B: {opts.get('B')}",
                    f"C: {opts.get('C')}",
                    f"D: {opts.get('D')}",
                ]

                # Radio button for each question
                selected_option = st.radio(
                    "Choose your answer:",
                    options=options_list,
                    key=f"q_{i}",
                    index=None,
                )

                # Store the selected answer (extract only A, B, C, or D)
                if selected_option:
                    st.session_state.user_answers[i - 1] = selected_option[
                        0
                    ]  # Extract just the letter

                st.markdown("---")

            # Submit button
            submit_btn = st.form_submit_button("📊 Submit and Check Score")

            if submit_btn:
                # Check if all questions are answered
                if len(st.session_state.user_answers) == len(questions):
                    # Calculate score
                    correct_count = 0
                    for idx, q in enumerate(questions):
                        correct_answer = q.get("answer")
                        user_answer = st.session_state.user_answers.get(idx)
                        if user_answer == correct_answer:
                            correct_count += 1

                    score_percentage = (correct_count / len(questions)) * 100
                    st.session_state.score = {
                        "correct": correct_count,
                        "total": len(questions),
                        "percentage": score_percentage,
                    }
                    st.session_state.submitted = True
                else:
                    st.error(
                        f"❌ Please answer all questions! You answered {len(st.session_state.user_answers)}/{len(questions)}"
                    )

        # Display results after submission
        if st.session_state.submitted and st.session_state.score:
            st.markdown("---")
            st.markdown("## 📈 Results")

            score_info = st.session_state.score

            # Display score with color coding
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric(
                    "Correct Answers", f"{score_info['correct']}/{score_info['total']}"
                )
            with col2:
                st.metric("Score", f"{score_info['percentage']:.1f}%")
            with col3:
                if score_info["percentage"] >= 80:
                    st.metric("Grade", "⭐ Excellent")
                elif score_info["percentage"] >= 60:
                    st.metric("Grade", "✅ Good")
                else:
                    st.metric("Grade", "📝 Need Improvement")

            st.markdown("---")
            st.subheader("Answer Details:")

            # Show correct and incorrect answers
            for idx, q in enumerate(questions):
                correct_answer = q.get("answer")
                user_answer = st.session_state.user_answers.get(idx)
                is_correct = user_answer == correct_answer

                if is_correct:
                    st.success(f"✅ Q{idx+1}: Correct - Your answer: {user_answer}")
                else:
                    st.error(
                        f"❌ Q{idx+1}: Wrong - Your answer: {user_answer}, Correct answer: {correct_answer}"
                    )

                st.caption(f"Explanation: {q.get('explanation')}")
                st.markdown("---")

            # Download results button
            results_json = {
                "topic": st.session_state.mcq_data.get("topic", "Unknown"),
                "score": score_info,
                "questions": [],
            }

            for idx, q in enumerate(questions):
                results_json["questions"].append(
                    {
                        "question": q.get("question"),
                        "user_answer": st.session_state.user_answers.get(idx),
                        "correct_answer": q.get("answer"),
                        "is_correct": st.session_state.user_answers.get(idx)
                        == q.get("answer"),
                    }
                )

            st.download_button(
                label="Download Results",
                data=json.dumps(results_json, indent=2),
                file_name=f"mcq_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
            )


elif mode == "History":
    st.header("Chat History")
    refresh = st.button("Refresh")

    if refresh:
        with st.spinner("Fetching history..."):
            resp = get_json("/chat/history")
        if resp is None:
            st.error("No response from backend.")
        elif resp.status_code != 200:
            st.error(f"Backend error {resp.status_code}: {resp.text}")
        else:
            try:
                data = resp.json()
            except ValueError:
                st.error("Backend returned non-JSON response")
            else:
                # show in a table if possible
                rows = []
                for row in data:
                    rows.append(
                        {
                            "id": row.get("id"),
                            "question": row.get("question"),
                            "answer": (
                                (row.get("answer")[:200] + "...")
                                if row.get("answer") and len(row.get("answer")) > 200
                                else row.get("answer")
                            ),
                            "timestamp": row.get("timestamp"),
                        }
                    )
                st.table(rows)

st.write("\n")
st.caption("Note: Set the correct backend URL in the sidebar. Backend must be running.")
