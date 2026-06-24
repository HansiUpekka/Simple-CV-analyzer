"""
app.py
------
The Flask web server — the "brain" connecting the frontend UI to our NLP/ML modules.

LEARNING NOTE — What is Flask?
  Flask is a lightweight Python web framework. It lets you define URL "routes"
  and attach Python functions to them. When the browser makes an HTTP request
  to a route, Flask calls the corresponding function and sends back the response.

  Routes used here:
    GET  /              → serve the frontend HTML (for convenience)
    GET  /api/jobs      → return list of sample jobs for the dropdown
    POST /api/analyze   → run NLP + ML analysis, return JSON results
    POST /api/feedback  → save user feedback to JSON file
    GET  /api/feedback/stats → return overall feedback statistics

HOW TO RUN:
  1. Install dependencies:    pip install -r requirements.txt
  2. Download spaCy model:    python -m spacy download en_core_web_sm
  3. Start the server:        python app.py
  4. Open browser:            http://localhost:5000
"""

import os
import pdfplumber
import io

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from nlp_analyzer import analyze_cv
from ml_scorer import compute_match_score, generate_suggestions
from feedback_store import save_feedback, get_recent_feedback, get_feedback_stats
from sample_jobs import get_all_jobs, get_job_by_id

# ---------------------------------------------------------------------------
# App Setup
# ---------------------------------------------------------------------------

app = Flask(__name__)

# CORS = Cross-Origin Resource Sharing.
# This allows our frontend (running as a file:// URL or on a different port)
# to make fetch() requests to this Flask server without being blocked by the browser.
CORS(app)

# Path to the frontend folder, relative to this file
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def serve_frontend():
    """Serve the frontend index.html directly from Flask (optional convenience)."""
    return send_from_directory(os.path.abspath(FRONTEND_DIR), "index.html")


@app.route("/frontend/<path:filename>")
def serve_static(filename):
    """Serve CSS, JS, and other static frontend files via /frontend/ prefix."""
    return send_from_directory(os.path.abspath(FRONTEND_DIR), filename)


@app.route("/<path:filename>")
def serve_static_root(filename):
    """
    Catch-all route: serve any file from the frontend directory.
    This allows index.html to reference 'styles.css' and 'app.js' as
    relative paths — the browser requests them as /styles.css and /app.js.
    API routes (/api/*) are registered before this, so they take priority.
    """
    frontend_abs = os.path.abspath(FRONTEND_DIR)
    file_path = os.path.join(frontend_abs, filename)
    if os.path.exists(file_path):
        return send_from_directory(frontend_abs, filename)
    return "", 404


@app.route("/api/jobs", methods=["GET"])
def get_jobs():
    """
    Return a list of available sample job descriptions.

    Response: [{ id, title, company }, ...]
    """
    return jsonify(get_all_jobs())


@app.route("/api/jobs/<job_id>", methods=["GET"])
def get_job(job_id):
    """
    Return the full text of a single job description by ID.

    Response: { id, title, company, description }
    """
    job = get_job_by_id(job_id)
    if not job:
        return jsonify({"error": f"Job '{job_id}' not found"}), 404
    return jsonify({**job, "id": job_id})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """
    Main analysis endpoint. Accepts CV text and a job description,
    runs NLP + ML analysis, and returns structured results.

    Request body (JSON or multipart form):
      {
        "cv_text":         "...",   # plain-text CV (required if no file)
        "job_description": "...",   # plain-text job description (required)
        "job_title":       "..."    # optional label for feedback storage
      }

    OR multipart/form-data with:
      cv_file:         a PDF file upload
      job_description: string field
      job_title:       string field

    Response: Full analysis JSON (see below)
    """
    # --- Parse inputs ---
    cv_text = ""
    job_description = ""
    job_title = "Unknown Role"

    content_type = request.content_type or ""

    if "multipart/form-data" in content_type:
        # PDF upload path
        job_description = request.form.get("job_description", "").strip()
        job_title = request.form.get("job_title", "Unknown Role").strip()

        if "cv_file" in request.files:
            cv_file = request.files["cv_file"]
            if cv_file.filename.lower().endswith(".pdf"):
                cv_text = _extract_text_from_pdf(cv_file.read())
            else:
                return jsonify({"error": "Only PDF files are supported."}), 400
        else:
            cv_text = request.form.get("cv_text", "").strip()
    else:
        # JSON body path
        data = request.get_json(silent=True) or {}
        cv_text = data.get("cv_text", "").strip()
        job_description = data.get("job_description", "").strip()
        job_title = data.get("job_title", "Unknown Role").strip()

    # --- Validation ---
    if not cv_text:
        return jsonify({"error": "CV text is required."}), 400
    if not job_description:
        return jsonify({"error": "Job description is required."}), 400
    if len(cv_text) < 50:
        return jsonify({"error": "CV text is too short. Please provide more content."}), 400

    # --- Run NLP Analysis (spaCy) ---
    nlp_result = analyze_cv(cv_text)

    # --- Run ML Scoring (TF-IDF + Cosine Similarity) ---
    ml_result = compute_match_score(cv_text, job_description)

    # --- Generate Suggestions ---
    suggestions = generate_suggestions(nlp_result, ml_result)

    # --- Assemble response ---
    response = {
        "success": True,
        "job_title": job_title,
        "match_score": ml_result["match_score"],
        "interpretation": ml_result["interpretation"],
        "score_color": ml_result["score_color"],
        "nlp": {
            "skills_found": nlp_result["skills_found"],
            "soft_skills_found": nlp_result["soft_skills_found"],
            "qualifications": nlp_result["qualifications"],
            "action_verbs_found": nlp_result["action_verbs_found"],
            "entities": nlp_result["entities"],
            "word_count": nlp_result["word_count"],
            "readability_note": nlp_result["readability_note"],
        },
        "ml": {
            "matching_keywords": ml_result["matching_keywords"],
            "missing_keywords": ml_result["missing_keywords"],
            "cv_keywords": ml_result["cv_keywords"],
            "score_breakdown": ml_result["score_breakdown"],
        },
        "suggestions": suggestions,
    }

    return jsonify(response)


@app.route("/api/feedback", methods=["POST"])
def submit_feedback():
    """
    Save user feedback for the most recent analysis.

    Request body (JSON):
      {
        "cv_snippet":   "...",   # first few chars of the CV
        "job_title":    "...",
        "score":        72.5,
        "rating":       "positive",   # or "negative"
        "comment":      "..."         # optional
      }
    """
    data = request.get_json(silent=True) or {}
    required = ["cv_snippet", "job_title", "score", "rating"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    if data["rating"] not in ("positive", "negative"):
        return jsonify({"error": "Rating must be 'positive' or 'negative'"}), 400

    entry = save_feedback(
        cv_snippet=data["cv_snippet"],
        job_title=data["job_title"],
        score=data["score"],
        rating=data["rating"],
        comment=data.get("comment", ""),
    )

    return jsonify({"success": True, "saved": entry})


@app.route("/api/feedback/stats", methods=["GET"])
def feedback_stats():
    """Return aggregate feedback statistics."""
    stats = get_feedback_stats()
    recent = get_recent_feedback(limit=3)
    return jsonify({"stats": stats, "recent": recent})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """
    Extract plain text from a PDF file's raw bytes using pdfplumber.

    LEARNING NOTE:
      PDFs don't store text as plain strings — they store drawing instructions.
      pdfplumber reconstructs the text by analysing those instructions.
      The quality of extraction depends on whether the PDF was made from
      real text (good) or scanned images (poor — would need OCR).
    """
    text_parts = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("  CV Analyzer — Flask Backend")
    print("  Running at: http://localhost:5000")
    print("=" * 60)
    # debug=True → auto-reloads when you edit Python files (great for learning!)
    app.run(debug=True, port=5000)
