# Automated Spoken Introduction Assessor

## 📌 Problem Statement
Nirmaan Education needs a tool to objectively assess student spoken introductions without human bias. The tool must evaluate transcripts based on a specific rubric, covering content, speech rate, grammar, clarity, and engagement.

## 🚀 Solution
This Streamlit-based application automates the assessment process. It takes a transcript and duration as input and provides:
- **Quantitative Score (0-100)**: Based on weighted rubric criteria.
- **Detailed Breakdown**: Per-criterion analysis (e.g., WPM, filler count, keyword coverage).
- **Constructive Feedback**: Actionable advice to help students improve.

### Key Features
- **Fairness**: Uses a standardized rubric and synonym mapping to ensure content is judged on meaning, not just specific words.
- **Transparency**: Shows exactly *why* a score was given (e.g., "You spoke at 150 WPM, which is Fast").
# 🎤 Automated Spoken Introduction Assessor

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.38.0-FF4B4B.svg)](https://streamlit.io/)
[![spaCy](https://img.shields.io/badge/spaCy-NLP-09A3D5.svg)](https://spacy.io/)
[![SentenceTransformers](https://img.shields.io/badge/SentenceTransformers-Semantic-orange.svg)](https://www.sbert.net/)

An AI-powered tool designed to objectively assess student spoken self-introductions. It combines **rule-based logic** with **advanced NLP** to evaluate transcripts against a standardized rubric, ensuring fairness and consistency.

---

## 🌟 Key Features

-   **📊 Rubric-Driven Evaluation**: The core logic is defined in an Excel file (`rubric/Case study for interns.xlsx`), making criteria and weights easily configurable by non-technical users.
-   **🧠 Semantic Understanding**: Uses `sentence-transformers` (all-MiniLM-L6-v2) to detect abstract concepts like "Ambition", "Values", or "Unique Facts" that simple keyword matching misses.
-   **🔍 Robust Entity Detection**: Utilizes **spaCy NER** to identify names and entities even when standard phrasing is missing.
-   **⚡ Instant Feedback**: Generates constructive, student-friendly feedback highlighting strengths and areas for improvement.
-   **📈 Detailed Breakdown**: Provides granular scores for Content, Speech Rate, Clarity, Grammar, and Engagement.

---

## 🛠️ Installation & Setup

### Prerequisites
-   Python 3.9 or higher
-   pip (Python package manager)

### Steps

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/TanmayMishra3124/Nirman_CaseStudy.git
    ```

2.  **Create a Virtual Environment**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Download NLP Models**
    The tool requires the spaCy English model.
    ```bash
    python -m spacy download en_core_web_sm
    ```

5.  **Run the Application**
    ```bash
    streamlit run app.py
    ```
    The app will open in your browser at `http://localhost:8501`.

---

## 📖 Usage Guide

1.  **Input Transcript**:
    -   **Paste Text**: Copy and paste the transcript of the student's introduction into the text area.
    -   **Upload File**: Upload a `.txt` file containing the transcript.
2.  **Set Duration**: Enter the duration of the speech in seconds (required to calculate Words Per Minute).
3.  **Evaluate**: Click the **Evaluate Introduction** button.
4.  **View Results**:
    -   **Overall Score**: A score out of 100.
    -   **Metrics**: Word count, WPM, Filler count.
    -   **Detailed Breakdown**: Expandable sections for each criterion showing specific feedback and technical details (e.g., detected keywords, semantic similarity scores).

---

## 🏗️ Project Architecture

The project is modularized for maintainability and scalability:

```
NIRMAN/
├── app.py                  # Main Streamlit application (UI & Orchestration)
├── core/
│   ├── rubric_loader.py    # Parses the Excel rubric & validation
│   ├── text_processing.py  # NLP pipeline (spaCy): Tokenization, NER, Fillers
│   ├── scoring_engine.py   # Hybrid Scoring Logic (Rules + Semantic AI)
│   └── feedback_generator.py # Generates qualitative feedback strings
├── rubric/
│   └── Case study for interns.xlsx # Configuration source of truth
├── requirements.txt        # Project dependencies
└── README.md               # Documentation
```

---

## 🧠 Scoring Logic

The tool uses a **Hybrid Evaluation Strategy**:

1.  **Rule-Based (Deterministic)**:
    -   **Speech Rate**: Calculated as `(Word Count / Duration) * 60`. Mapped to rubric ranges (e.g., 111-140 WPM = Ideal).
    -   **Clarity**: Filler word density (um, uh, like). Lower is better.
    -   **Grammar**: Error rate detection using `language-tool-python`.

2.  **Keyword Matching (Surface Level)**:
    -   Checks for mandatory items like "Name", "Age", "School" using a robust synonym dictionary (e.g., "myself" maps to "Name").
    -   Uses **NER** (Named Entity Recognition) as a fallback to find names if keywords are missing.

3.  **Semantic Search (Deep Level)**:
    -   For "Good to Have" criteria (e.g., "Ambition", "Unique Fact"), exact keywords often fail.
    -   We encode the transcript sentences and rubric criteria into vector embeddings using **Sentence-Transformers**.
    -   **Cosine Similarity** is calculated; if a sentence matches the *meaning* of a criterion (Threshold > 0.25), it is marked as found.

---

## 🧮 Scoring Formula & Weights

The final score (0-100) is calculated as a weighted sum of the following components, as defined in the rubric:

| Component | Weight | Description |
| :--- | :--- | :--- |
| **Content & Structure** | **40%** | Presence of mandatory items (Name, Age, etc.) and "Good to Have" items (Ambition, Unique Facts). |
| **Language & Grammar** | **20%** | Grammatical correctness and vocabulary usage. |
| **Clarity** | **15%** | Minimal use of filler words (um, uh, like) and clear articulation. |
| **Engagement** | **15%** | Sentiment analysis (positive/energetic tone) and flow. |
| **Speech Rate** | **10%** | Optimal pacing (111-140 WPM is ideal). |

**Total Score** = `(Content * 0.4) + (Grammar * 0.2) + (Clarity * 0.15) + (Engagement * 0.15) + (Speech Rate * 0.1)`

---

## 🚀 Deployment

### Option 1: Streamlit Cloud (Recommended)
1.  Push this code to a public GitHub repository.
2.  Go to [Streamlit Cloud](https://streamlit.io/cloud).
3.  Connect your GitHub account and select the repository.
4.  Set the main file path to `app.py`.
5.  Click **Deploy**.

### Option 2: Docker / Custom Server
Expose port `8501` and run the start command:
```bash
streamlit run app.py --server.port=8501 --server.address=0.0.0.0
```

👉 **[Read the Detailed Local Deployment Guide](DEPLOYMENT.txt)** for step-by-step server setup instructions.

---

## ⚖️ Design Decisions

-   **Rubric as Code**: The Excel file is treated as the configuration source. This allows instructional designers to tweak weights and criteria without touching the Python code.
-   **Fail-Safe Grammar**: The grammar checker attempts to use a local library, falls back to a public API, and has a heuristic fallback to ensure the app never crashes due to missing Java dependencies.
-   **Performance Caching**: AI models (spaCy, Sentence-Transformers) are cached using `@st.cache_resource` to ensure sub-second response times after the initial load.
