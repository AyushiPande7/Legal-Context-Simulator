from openai import OpenAI
import streamlit as st
import pdfplumber
import re
import pandas as pd 
import io

client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

st.set_page_config(page_title="Legal Context Simulator", layout="wide")

# 🎨 Custom CSS styling for better layout and readability
st.markdown("""
<style>
/* Global background and font */
body {
    background-color: #f9fafb;
    font-family: 'Segoe UI', sans-serif;
}
section.main > div {
    padding-top: 1rem;
    padding-bottom: 1rem;
}

/* Title styling */
h1 {
    color: #2c3e50;
}

/* Clause card design */
div[data-testid="stMarkdownContainer"] > div {
    margin-bottom: 15px;
    border-radius: 10px;
    padding: 15px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
}

/* Highlighted keywords */
mark {
    background-color: #fff59d;
    border-radius: 3px;
    padding: 0 3px;
}

/* Info boxes and metrics */
[data-testid="stMetricValue"] {
    font-size: 1.4rem;
}
</style>
""", unsafe_allow_html=True)

# Hide default sidebar toggle (">" icon)
hide_sidebar_style = """
    <style>
        [data-testid="collapsedControl"] {
            display: none
        }
    </style>
"""
st.markdown(hide_sidebar_style, unsafe_allow_html=True)
# Sidebar toggle logic
if "show_sidebar" not in st.session_state:
    st.session_state.show_sidebar = True

# Custom toggle button
with st.container():
    if st.button("☰", help="Toggle menu (clauses guide)"):
        st.session_state.show_sidebar = not st.session_state.show_sidebar
# Sidebar content (shown conditionally)
if st.session_state.show_sidebar:
    with st.sidebar:
        st.markdown("## 🧾 Legal Context Guide")
        st.markdown("""
        This tool uses AI to help you:
        - 📄 Extract clauses from contract PDFs  
        - 🎯 Match them with your legal goals  
        - ✅ Know if a clause supports or harms your objective  
        - 📊 Get a summary

        ---  
        **How to Use**
        1. Upload a PDF  
        2. Select your goal  
        3. View analysis  
        4. Download the report

        🛡️ *No legal knowledge required.*
        """)

st.title("Legal Context Simulator")
st.write("Upload your contract PDF, set your goals, and analyze clauses.")

# 🧱 Create two columns: left (main) and right (instructions)
col1, col2 = st.columns([2, 1])  # 2:1 ratio means left is wider

# 👈 Left column — user input area
with col1:
    st.markdown("### 🎯 Step 1: Set Your Goal")
    user_goal = st.selectbox(
        "What is your top priority?",
        ["Avoid termination", "Prefer clear communication", "Ensure confidentiality", "Limit liability"]
    )

    st.markdown("### 📄 Step 2: Upload Your Contract PDF")
    uploaded_file = st.file_uploader("Upload your PDF", type=["pdf"])

# 👉 Right column — instructions/help
with col2:
    st.markdown("### 📘 How to Use")
    st.info(
        """
        1️⃣ **Choose your goal** – e.g., avoid termination  
        2️⃣ **Upload** your contract PDF  
        3️⃣ The app will extract & analyze clauses  
        4️⃣ Scroll down to view the results  
        """
    )


# Clause classification rules
clause_labels = {
    "termination": ["termination", "revocation", "cancel", "end of contract"],
    "communication": ["communication", "notice", "inform", "notify", "message"],
    "confidentiality": ["confidential", "privacy", "non-disclosure", "secrecy"],
    "liability": ["liability", "damages", "indemnity", "responsibility"]
}

# Scoring logic based on selected goal
def get_score(label, goal):
    # Map each goal to its relevant clause label
    goal_to_label = {
        "Avoid termination": "termination",
        "Prefer clear communication": "communication",
        "Ensure confidentiality": "confidentiality",
        "Limit liability": "liability"
    }

    mapped_label = goal_to_label.get(goal, "")
    print(f"[DEBUG] Clause Label: {label} | User Goal: {goal} → Mapped to: {mapped_label}")  # ← ADD THIS
    
    if label == mapped_label:
        if "avoid" in goal.lower() or "limit" in goal.lower():
            return "❌ Harms Goal"
        elif "prefer" in goal.lower() or "ensure" in goal.lower():
            return "✅ Supports Goal"
        else:
            return "⚠️ Neutral"
    else:
        return "⚠️ Not Related"



# Label clauses
def label_clause(text):
    text = text.lower()
    for label, keywords in clause_labels.items():
        if any(k in text for k in keywords):
            return label
    return "other"

def extract_text_from_pdf(uploaded_file):
    text = ""
    try:
        with pdfplumber.open(uploaded_file) as pdf:
            for page_num, page in enumerate(pdf.pages):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                except Exception as e:
                    st.warning(f"⚠️ Skipped page {page_num+1} due to error: {e}")
    except Exception as e:
        st.error(f"❌ Failed to open PDF: {e}")
    return text

def split_clauses(text):
    clause_pattern = re.compile(r'(?:^|\n)(\d{1,2}\. .*?)(?=\n\d{1,2}\. |\Z)', re.DOTALL)
    return clause_pattern.findall(text)

# Extract and display clauses
if uploaded_file is not None:
    text = extract_text_from_pdf(uploaded_file)

    if text.strip():
        st.toast("📄 PDF loaded and processed successfully!")
        clauses = split_clauses(text)
        clause_data = []

        for i, clause in enumerate(clauses, 1):
            label = label_clause(clause)
            score = get_score(label, user_goal)
            clause_data.append({
                "Clause #": i,
                "Label": label.upper(),
                "Score": score,
                "Text": clause.strip()
            })

        # ✅ Move summary counts here
        total_clauses = len(clause_data)
        helpful = sum(1 for c in clause_data if "✅" in c['Score'])
        harmful = sum(1 for c in clause_data if "❌" in c['Score'])
        neutral = total_clauses - helpful - harmful

        st.success(f"Parsed {total_clauses} clauses successfully!")

        # 🧮 Display summary metrics
        st.markdown("### 📊 Clause Alignment Summary")
        col1, col2, col3 = st.columns(3)
        col1.metric("✅ Supports Goal", helpful)
        col2.metric("❌ Harms Goal", harmful)
        col3.metric("⚠️ Neutral/Other", neutral)

        # 🧩 Clause filters
        st.markdown("### 🎛️ Filter Clauses")

        # Unique categories and scores from your data
        available_labels = sorted(set(c["Label"] for c in clause_data))
        available_scores = ["✅ Supports Goal", "❌ Harms Goal", "⚠️ Not Related"]

        selected_labels = st.multiselect("Filter by Clause Category", options=available_labels, default=available_labels)
        selected_scores = st.multiselect("Filter by Score", options=available_scores, default=available_scores)

        # 🧠 Explanation for each clause category
        clause_explanations = {
            "TERMINATION": "🔚 **Termination clauses** explain how and when the contract can be ended by either party.",
            "COMMUNICATION": "📢 **Communication clauses** specify how important messages should be shared between parties.",
            "CONFIDENTIALITY": "🔒 **Confidentiality clauses** protect sensitive information from being disclosed.",
            "LIABILITY": "⚖️ **Liability clauses** define who is responsible in case of losses or damages.",
            "OTHER": "📎 **Other clauses** don't directly match the selected legal goals but may still be important."
        }

        # 📦 Scrollable clauses
        with st.expander(f"📋 View All {total_clauses} Clauses with Scores", expanded=False):
            for c in clause_data:
                if c["Label"] not in selected_labels or c["Score"] not in selected_scores:
                    continue
                # Choose background color based on score
                if "✅" in c['Score']:
                    bg_color = "#d4edda"  # light green
                    border_color = "#28a745"
                elif "❌" in c['Score']:
                    bg_color = "#f8d7da"  # light red
                    border_color = "#dc3545"
                else:
                    bg_color = "#fff3cd"  # light yellow
                    border_color = "#ffc107"

                # Keyword highlighting
                keywords = clause_labels.get(c['Label'].lower(), [])
                clause_text = c['Text']
                for word in keywords:
                    pattern = re.compile(re.escape(word), re.IGNORECASE)
                    clause_text = pattern.sub(f"<mark>{word}</mark>", clause_text)

                # Highlight keywords in the clause text
                highlighted_text = c['Text']
                for keyword in clause_labels.get(c["Label"].lower(), []):
                    pattern = re.compile(rf"\b({re.escape(keyword)})\b", re.IGNORECASE)
                    highlighted_text = pattern.sub(r"<mark style='background-color: #ffecb3; font-weight:bold;'>\1</mark>", highlighted_text)

                clause_text_html = highlighted_text.replace('\n', '<br>')


                explanation = clause_explanations.get(c['Label'], clause_explanations["OTHER"])
                st.markdown(explanation)


                # Render styled HTML
                st.markdown(
                    f"""
                    <div style="background-color:{bg_color}; color:black; padding:15px; 
                        border-radius:10px; margin-bottom:15px; 
                        border-left: 6px solid {border_color};">
                        <strong>Clause {c['Clause #']}</strong><br>
                        <strong>Category:</strong> <code>{c['Label']}</code><br>
                        <strong>Score:</strong> {c['Score']}<br>
                        <p style="margin-top: 10px; font-size: 0.9rem;">{explanation}</p>
                        {clause_text_html}
                    </div>
                    """, 
                    unsafe_allow_html=True
                )

# 👩‍⚖️ Add AI Assistant
st.markdown("## 🤖 Legal Assistant")

# Create a two-column layout
left_col, right_col = st.columns([2, 1])  # Wider content left, assistant on the right

# Place AI assistant on the right
with right_col:
    chat_container = st.container()
    with chat_container:
        st.markdown("### 💬 Ask the Legal Assistant")

        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []

        with st.form("ask_legal_bot"):
            user_question = st.text_input("Type your legal question...")
            submitted = st.form_submit_button("Ask")

            if submitted and user_question.strip():
            # Append user's question
                st.session_state.chat_history.append({"role": "user", "content": user_question})

            # Send request to OpenAI
                # MOCK RESPONSE for development/testing without API quota
                try:
                    mock_responses = {
                        "termination": "🔚 A termination clause defines how and when the contract can be ended by either party. It's important to know under what conditions a contract can be canceled.",
                        "confidentiality": "🔒 A confidentiality clause ensures that sensitive information shared under the contract is not disclosed to unauthorized parties.",
                        "liability": "⚖️ A liability clause outlines who will be held responsible if something goes wrong or there are damages.",
                        "communication": "📢 A communication clause governs how both parties should exchange important information, such as notices and updates.",
                    }

                    # Very basic keyword-based fallback
                    user_lower = user_question.lower()
                    if "termination" in user_lower:
                        reply = mock_responses["termination"]
                    elif "confidential" in user_lower or "privacy" in user_lower:
                        reply = mock_responses["confidentiality"]
                    elif "liability" in user_lower or "damages" in user_lower:
                        reply = mock_responses["liability"]
                    elif "communication" in user_lower or "notice" in user_lower:
                        reply = mock_responses["communication"]
                    else:
                        reply = "🧠 I'm currently in offline mode. Here's a general legal tip: Always read clauses carefully and match them with your goals."

                    st.session_state.chat_history.append({"role": "assistant", "content": reply})

                except Exception as e:
                    st.session_state.chat_history.append({"role": "assistant", "content": f"❌ Error: {e}"})
        st.markdown(
            """
            <div style='height: 400px; overflow-y: auto; padding: 10px; border: 1px solid #ccc; border-radius: 10px; background: #f9f9f9;'>
            """,
            unsafe_allow_html=True,
        )
    # Show chat history
    # Show chat history
    for msg in st.session_state.chat_history[::-1]:
        role = "👤 You" if msg["role"] == "user" else "🤖 Assistant"
        st.markdown(f"**{role}:** {msg['content']}")

    st.markdown("</div>", unsafe_allow_html=True)

    # ⬇️ Only show download once
    if uploaded_file is not None:
        text = extract_text_from_pdf(uploaded_file)

        if text.strip():
            df = pd.DataFrame(clause_data)
            st.download_button(
                label="📥 Download Clause Analysis as CSV",
                data=df.to_csv(index=False).encode('utf-8'),
                file_name='clause_analysis.csv',
                mime='text/csv',
                key="download_csv_button_2"
            )
        else:
            st.warning("No text could be extracted from this PDF.")

        