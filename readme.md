# 🤖 CV Analyzer AI

> An AI-powered CV analysis tool built for **learning** NLP and Machine Learning concepts.
> Uses **spaCy** for natural language processing and **scikit-learn** for ML-based matching.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-green?logo=flask)
![spaCy](https://img.shields.io/badge/spaCy-3.7-9cf?logo=spacy)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.5-orange)

---

## 📸 Features

- **Match Score** — How well your CV matches a job description (0–100%)
- **Keyword Gaps** — What the JD mentions that your CV is missing
- **Skill Detection** — 80+ technical skills and soft skills detected via NLP
- **Named Entities** — Companies, dates, locations extracted by spaCy
- **Action Verb Analysis** — Detects strong impact language in your CV
- **Improvement Suggestions** — AI-generated, rule-based career advice
- **PDF Upload** — Upload your CV as a PDF file
- **Feedback Loop** — Rate the analysis; feedback saved as labeled training data

---

## 🏗️ Architecture

```
Simple CV analyzer/
├── backend/
│   ├── app.py              # Flask API server
│   ├── nlp_analyzer.py     # spaCy NLP pipeline
│   ├── ml_scorer.py        # TF-IDF + Cosine Similarity scoring
│   ├── feedback_store.py   # JSON-based feedback persistence
│   ├── sample_jobs.py      # Demo job descriptions
│   ├── feedback.json       # Created automatically on first feedback
│   └── requirements.txt
└── frontend/
    ├── index.html          # Single-page app
    ├── styles.css          # Dark glassmorphism UI
    └── app.js              # Fetch API + result rendering
```

---

## 🚀 Setup & Run

### Prerequisites
- Python 3.10 or higher
- pip

### Step 1 — Install dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Step 2 — Download the spaCy language model
```bash
python -m spacy download en_core_web_sm
```
> This downloads a 12MB pre-trained English NLP model.
> You only need to do this **once**.

### Step 3 — Start the Flask backend
```bash
python backend/app.py
```
You should see:
```
============================================================
  CV Analyzer — Flask Backend
  Running at: http://localhost:5000
============================================================
```

### Step 4 — Open the frontend
Open `frontend/index.html` in your browser, **or** navigate to `http://localhost:5000` (Flask will also serve the frontend).

---

## 🎓 Concept Explanations

### 1. Natural Language Processing (NLP) with spaCy

spaCy loads a **pre-trained model** (`en_core_web_sm`) trained on millions of web pages.
When you pass text through it, it performs:

| Process | What it does | Example |
|---|---|---|
| **Tokenization** | Splits text into words & punctuation | `"I led a team"` → `["I", "led", "a", "team"]` |
| **POS Tagging** | Labels each word's part of speech | `"led"` → `VERB` |
| **NER** | Identifies named entities | `"Google"` → `ORG`, `"2023"` → `DATE` |

We then match tokens against a **skills vocabulary** (80+ tech/soft skills) using regex word-boundary matching.

### 2. TF-IDF Vectorization

**TF-IDF** = Term Frequency × Inverse Document Frequency.

```
TF  = how often a word appears in THIS document
IDF = log(total docs / docs containing this word)
```

A word scores HIGH if it appears often in YOUR CV but rarely in general text — meaning it's important and distinctive to your document.

**Example:**
```
Word "python" in CV:   TF=0.05, IDF=2.3 → TF-IDF = 0.115
Word "the" in CV:      TF=0.12, IDF=0.1 → TF-IDF = 0.012  (filtered as stop word)
```

### 3. Cosine Similarity

Once we have two TF-IDF vectors (one for CV, one for JD), we measure the **angle between them**:

```
similarity = cos(θ) = (CV · JD) / (|CV| × |JD|)
```

- `cos(0°) = 1.0` → identical content → 100% match
- `cos(90°) = 0.0` → no shared content → 0% match

This is the same technique used in:
- Google Search
- Plagiarism detectors  
- Netflix recommendations
- Automated resume screening (ATS systems)

### 4. The Feedback Loop

Every time a user rates an analysis:

```json
{
  "cv_snippet": "Python developer with 3 years...",
  "job_title": "Software Engineer",
  "score": 72.5,
  "rating": "positive",
  "comment": "Very accurate!"
}
```

This becomes **labeled training data**. With enough data you could:

```python
from sklearn.linear_model import LogisticRegression

# Features: TF-IDF vectors
# Labels: user ratings (1=positive, 0=negative)
model = LogisticRegression()
model.fit(X_train, y_train)
```

---

## 🔌 API Reference

### `GET /api/jobs`
Returns list of sample job descriptions.

### `GET /api/jobs/{id}`
Returns full text of a job description. IDs: `software_engineer`, `data_scientist`, `marketing_manager`, `ux_designer`, `project_manager`.

### `POST /api/analyze`
**JSON body:**
```json
{
  "cv_text": "Your CV text here...",
  "job_description": "Job description here...",
  "job_title": "Software Engineer"
}
```

**Response:**
```json
{
  "match_score": 72.5,
  "interpretation": "Good match...",
  "score_color": "good",
  "nlp": {
    "skills_found": ["python", "docker", "aws"],
    "soft_skills_found": ["leadership"],
    "qualifications": ["bsc"],
    "action_verbs_found": ["developed", "led"],
    "entities": { "ORG": ["Google"], "DATE": ["2021"] },
    "word_count": 420,
    "readability_note": "CV length looks good."
  },
  "ml": {
    "matching_keywords": ["python", "machine learning"],
    "missing_keywords": ["kubernetes", "terraform"],
    "score_breakdown": { "cv_unique_terms": 87, "jd_unique_terms": 62, "shared_terms": 14 }
  },
  "suggestions": ["Add keywords from the job description..."]
}
```

### `POST /api/feedback`
```json
{
  "cv_snippet": "...",
  "job_title": "Software Engineer",
  "score": 72.5,
  "rating": "positive",
  "comment": "Helpful!"
}
```

---

## 🧩 How to Extend This

| Feature | What to learn | How |
|---|---|---|
| Train a real ML classifier | scikit-learn | Collect 500+ feedback entries, train `LogisticRegression` on TF-IDF features |
| Use BERT embeddings | HuggingFace Transformers | Replace TF-IDF with `sentence-transformers` for semantic (meaning-aware) similarity |
| Add OCR for scanned PDFs | pytesseract | Install Tesseract + pytesseract for image-based PDF text extraction |
| Store feedback in a database | SQLite + SQLAlchemy | Replace `feedback.json` with a proper relational DB |
| Deploy online | Render / Railway | Add a `Procfile` and deploy the Flask app for free |

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `flask` | Web framework — handles HTTP routes |
| `flask-cors` | Allows the browser to call the API |
| `spacy` | NLP pipeline — tokenization, NER, POS tagging |
| `scikit-learn` | TF-IDF vectorizer + cosine similarity |
| `pdfplumber` | Extracts text from PDF files |
| `numpy` | Numerical operations (used by scikit-learn) |

---

*Built for learning. Every file is heavily commented to explain the concepts.*
