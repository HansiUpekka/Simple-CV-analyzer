"""
ml_scorer.py
------------
Uses scikit-learn to compute a match score between a CV and a Job Description.

LEARNING NOTE — How TF-IDF + Cosine Similarity works:

  Step 1 — TF-IDF Vectorization:
    TF-IDF stands for "Term Frequency – Inverse Document Frequency".
    It converts raw text into a numerical vector (list of numbers).
    Each dimension in the vector represents a word/phrase from the vocabulary.
    The value is HIGH if the word appears often in THIS document
    but rarely across ALL documents (making it "important" to this document).

    Example:
      CV text: "python developer machine learning"
      JD text: "python engineer machine learning AWS"

      After TF-IDF, each becomes a vector like:
        CV: [0.5, 0.0, 0.4, 0.4, 0.0]   (python, engineer, developer, ml, aws)
        JD: [0.4, 0.4, 0.0, 0.4, 0.4]

  Step 2 — Cosine Similarity:
    Measures the ANGLE between two vectors.
    - If both vectors point in the same direction → score = 1.0 (identical content)
    - If they point in opposite directions → score = 0.0 (no overlap)
    This is better than just counting shared words because it accounts for
    word importance (via TF-IDF weights).

  This is the same technique used in:
    - Search engines (comparing query to documents)
    - Plagiarism detectors
    - Recommendation systems
    - Automated resume screening software
"""

import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def compute_match_score(cv_text: str, jd_text: str) -> dict:
    """
    Compare a CV to a Job Description and return a match analysis.

    Args:
        cv_text:  The full text of the candidate's CV.
        jd_text:  The full text of the job description.

    Returns a dict with:
      - match_score:        0–100 float (how well the CV matches the JD)
      - matching_keywords:  words/phrases in BOTH the CV and the JD
      - missing_keywords:   important words from the JD NOT found in the CV
      - cv_keywords:        top keywords extracted from the CV alone
      - score_breakdown:    dict explaining what influenced the score
    """
    # --- Preprocess ---
    cv_clean = _preprocess(cv_text)
    jd_clean = _preprocess(jd_text)

    # --- TF-IDF Vectorization ---
    # We fit the vectorizer on BOTH documents together so they share a vocabulary.
    # ngram_range=(1,2) means we consider single words AND two-word phrases (bigrams)
    # e.g., "machine learning" is treated as one feature, not just "machine" + "learning"
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),       # include bigrams
        stop_words="english",     # ignore common words like "the", "and", "is"
        max_features=500,         # only keep top 500 features (for speed)
        min_df=1,                 # include words that appear at least once
        sublinear_tf=True,        # apply log normalization to term frequencies
    )

    # fit_transform returns a matrix: each row = one document's TF-IDF vector
    tfidf_matrix = vectorizer.fit_transform([cv_clean, jd_clean])
    cv_vector = tfidf_matrix[0]   # row 0 = CV
    jd_vector = tfidf_matrix[1]   # row 1 = Job Description

    # --- Cosine Similarity ---
    # Result is a 1x1 matrix, so we take [0][0] to get the scalar
    similarity = cosine_similarity(cv_vector, jd_vector)[0][0]
    match_score = round(float(similarity) * 100, 1)

    # --- Keyword Analysis ---
    feature_names = vectorizer.get_feature_names_out()

    # Get the TF-IDF weights for each term in each document
    cv_weights = cv_vector.toarray()[0]
    jd_weights = jd_vector.toarray()[0]

    # Top keywords from JD (sorted by weight in JD)
    jd_top_indices = jd_weights.argsort()[::-1][:30]  # top 30 JD terms
    jd_top_keywords = [feature_names[i] for i in jd_top_indices if jd_weights[i] > 0]

    # Top keywords from CV
    cv_top_indices = cv_weights.argsort()[::-1][:20]  # top 20 CV terms
    cv_keywords = [feature_names[i] for i in cv_top_indices if cv_weights[i] > 0]

    # Matching: keywords important in JD that also appear in CV
    matching_keywords = [
        kw for kw in jd_top_keywords
        if cv_weights[list(feature_names).index(kw)] > 0
    ]

    # Missing: keywords important in JD but absent from CV
    missing_keywords = [
        kw for kw in jd_top_keywords
        if cv_weights[list(feature_names).index(kw)] == 0
    ]

    # --- Score Interpretation ---
    if match_score >= 75:
        interpretation = "Excellent match! Your CV closely aligns with this role."
        color = "excellent"
    elif match_score >= 55:
        interpretation = "Good match. A few targeted improvements could make your CV stand out."
        color = "good"
    elif match_score >= 35:
        interpretation = "Moderate match. Consider incorporating more keywords from the job description."
        color = "moderate"
    else:
        interpretation = "Low match. Your CV may need significant tailoring for this specific role."
        color = "low"

    return {
        "match_score": match_score,
        "interpretation": interpretation,
        "score_color": color,
        "matching_keywords": matching_keywords[:15],   # cap at 15 for UI
        "missing_keywords": missing_keywords[:15],
        "cv_keywords": cv_keywords[:10],
        "score_breakdown": {
            "algorithm": "TF-IDF Cosine Similarity",
            "cv_unique_terms": int((cv_weights > 0).sum()),
            "jd_unique_terms": int((jd_weights > 0).sum()),
            "shared_terms": len(matching_keywords),
        }
    }


def generate_suggestions(nlp_result: dict, ml_result: dict) -> list[str]:
    """
    Generate human-readable improvement suggestions based on the NLP and ML results.

    LEARNING NOTE:
      These are rule-based heuristics — a simple but effective form of AI.
      In a production system, you might use a language model (like GPT) to
      generate personalised suggestions based on the full CV and JD text.

    Returns a list of suggestion strings.
    """
    suggestions = []

    # Suggestion based on match score
    score = ml_result["match_score"]
    if score < 55 and ml_result["missing_keywords"]:
        top_missing = ", ".join(f'"{k}"' for k in ml_result["missing_keywords"][:5])
        suggestions.append(
            f"Add keywords from the job description to your CV: {top_missing}. "
            "Recruiters and ATS systems scan for exact matches."
        )

    # Suggestion based on action verbs
    if len(nlp_result["action_verbs_found"]) < 3:
        suggestions.append(
            "Use more strong action verbs (e.g., 'developed', 'led', 'achieved', 'optimised') "
            "to make your experience bullet points more impactful."
        )

    # Suggestion based on qualifications
    if not nlp_result["qualifications"]:
        suggestions.append(
            "Ensure your qualifications/certifications are clearly stated. "
            "Include your degree name, institution, and graduation year."
        )

    # Suggestion based on soft skills
    if len(nlp_result["soft_skills_found"]) < 2:
        suggestions.append(
            "Include soft skills such as 'communication', 'teamwork', or 'leadership' "
            "— many job descriptions look for these alongside technical skills."
        )

    # Suggestion based on CV word count
    word_count = nlp_result["word_count"]
    if word_count < 200:
        suggestions.append(
            "Your CV appears short. Aim for 400–700 words for most roles. "
            "Add quantified achievements (e.g., 'Increased sales by 30%')."
        )
    elif word_count > 900:
        suggestions.append(
            "Your CV is quite long. Consider condensing older experience "
            "and removing irrelevant information. Aim for 1–2 pages."
        )

    # Suggest quantifying achievements if no numbers detected
    if not re.search(r"\d+%|\d+x|\$\d+|£\d+|\d+ years?", nlp_result.get("readability_note", "") + str(nlp_result)):
        suggestions.append(
            "Quantify your achievements where possible — e.g., "
            "'Reduced API response time by 40%' is far more compelling than 'improved performance'."
        )

    # If everything looks great
    if not suggestions:
        suggestions.append(
            "Your CV looks well-optimised for this role! "
            "Consider tailoring your personal summary to mirror the job description's language."
        )

    return suggestions


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _preprocess(text: str) -> str:
    """
    Basic text preprocessing:
      - Lowercase
      - Remove URLs
      - Remove email addresses
      - Remove phone numbers
      - Collapse multiple whitespace to single space

    LEARNING NOTE: Preprocessing is crucial in NLP. "Python" and "python"
    should be treated as the same word, and noise like URLs shouldn't
    affect the semantic similarity score.
    """
    text = text.lower()
    text = re.sub(r"http\S+", " ", text)                    # remove URLs
    text = re.sub(r"\S+@\S+", " ", text)                    # remove emails
    text = re.sub(r"\+?\d[\d\s\-().]{7,}\d", " ", text)    # remove phone numbers
    text = re.sub(r"\s+", " ", text).strip()                 # normalise whitespace
    return text
