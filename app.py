import streamlit as st
import pandas as pd
from core.rubric_loader import RubricLoader
from core.text_processing import TextProcessing
from core.scoring_engine import ScoringEngine
from core.feedback_generator import FeedbackGenerator

# Page Config
st.set_page_config(
    page_title="Nirmaan AI - Intro Assessor",
    page_icon="🎤",
    layout="wide"
)

# Title and Header
st.title("🎤 Automated Spoken Introduction Assessor")
st.markdown("""
This tool evaluates your spoken self-introduction based on the Nirmaan Education rubric.
It analyzes content, speech rate, clarity, grammar, and engagement.
""")

# Sidebar
with st.sidebar:
    st.header("About")
    st.info("""
    **How it works:**
    1. Paste your transcript.
    2. Enter the duration of your speech.
    3. Get instant feedback!
    """)
    st.warning("Note: This is an automated tool. Use the feedback as a guide to improve.")

# Initialize Core Modules with Caching
@st.cache_resource
def load_resources():
    rubric_loader = RubricLoader("rubric/Case study for interns.xlsx")
    rubric_data = rubric_loader.load()
    
    tp = TextProcessing()
    engine = ScoringEngine(rubric_data)
    feedback_gen = FeedbackGenerator()
    return rubric_data, tp, engine, feedback_gen

try:
    rubric_data, tp, engine, feedback_gen = load_resources()
except Exception as e:
    st.error(f"Critical Error: Failed to initialize application resources. {e}")
    st.stop()

# Input Section
col1, col2 = st.columns([2, 1])

with col1:
    tab1, tab2 = st.tabs(["Paste Text", "Upload File"])
    transcript = ""
    
    with tab1:
        transcript_input = st.text_area("Paste your introduction transcript here:", height=200, placeholder="Hi, my name is...")
        if transcript_input:
            transcript = transcript_input
            
    with tab2:
        uploaded_file = st.file_uploader("Upload a text file", type=["txt"])
        if uploaded_file is not None:
            transcript = uploaded_file.read().decode("utf-8")
            st.success("File uploaded successfully!")
            with st.expander("View Content"):
                st.text(transcript)

with col2:
    duration = st.number_input("Duration (seconds):", min_value=10, max_value=600, value=60, step=5)
    st.caption(f"Approx {duration/60:.1f} minutes")

if st.button("Evaluate Introduction", type="primary"):
    if not transcript.strip():
        st.warning("Please provide a transcript.")
    else:
        with st.spinner("Analyzing..."):
            # Process
            stats = tp.process(transcript)
            
            # Score
            evaluation = engine.evaluate(stats, duration)
            
            # Feedback
            feedback = feedback_gen.generate(evaluation)
            
            # Display Results
            st.divider()
            
            # Overall Score
            score_col, stat_col = st.columns([1, 2])
            with score_col:
                total = evaluation['total_score']
                st.metric(label="Overall Score", value=f"{total:.1f} / 100")
                if total >= 80:
                    st.success("Excellent!")
                elif total >= 60:
                    st.warning("Good, but room for improvement.")
                else:
                    st.error("Needs work.")
            
            with stat_col:
                c1, c2, c3 = st.columns(3)
                c1.metric("Word Count", stats['word_count'])
                c2.metric("WPM", f"{evaluation['breakdown']['speech_rate']['wpm']:.0f}")
                c3.metric("Fillers", stats['filler_count'])

            # Detailed Breakdown
            st.subheader("Detailed Breakdown")
            
            criteria_order = ["content_structure", "speech_rate", "language_grammar", "clarity", "engagement"]
            criteria_labels = {
                "content_structure": "Content & Structure",
                "speech_rate": "Speech Rate",
                "language_grammar": "Language & Grammar",
                "clarity": "Clarity",
                "engagement": "Engagement"
            }
            
            for key in criteria_order:
                data = evaluation['breakdown'].get(key)
                if not data: continue
                
                with st.expander(f"{criteria_labels[key]} (Score: {data['score']} / {data['max_score']})"):
                    st.write(f"**Feedback:** {feedback.get(key, '')}")
                    
                    # Technical details
                    st.caption("Technical Details:")
                    if key == "content_structure":
                        st.write(f"- Found Keywords: {', '.join(data['found_must'])}")
                        if data.get('found_good_scores'):
                            st.write("**Good to Have (with detection method):**")
                            for kw, method in data['found_good_scores'].items():
                                st.write(f"- {kw}: *{method}*")
                        st.write(f"- Salutation Score: {data['salutation_score']}")
                    elif key == "speech_rate":
                        st.write(f"- Rate: {data['wpm']} WPM ({data['label']})")
                    elif key == "clarity":
                        st.write(f"- Filler Rate: {data['filler_rate']:.1f}%")
                        if data['fillers_found']:
                            st.write(f"- Fillers: {', '.join(set(data['fillers_found']))}")
                    elif key == "engagement":
                        st.write(f"- Sentiment Score: {data['sentiment_val']:.2f}")
                    elif key == "language_grammar":
                        st.write(f"- Grammar Score: {data['grammar_val']:.2f}")
