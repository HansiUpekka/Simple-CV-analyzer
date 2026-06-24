"""
nlp_analyzer.py
---------------
Uses spaCy to perform Natural Language Processing on a CV text.

LEARNING NOTE — What is NLP?
  Natural Language Processing (NLP) is the branch of AI that deals with
  understanding and generating human language.

  spaCy is a Python library that provides a pre-trained "pipeline" which can:
    - Tokenize text (split into words/punctuation)
    - Tag Parts of Speech (noun, verb, adjective, etc.)
    - Recognize Named Entities (people, organizations, dates, locations)

  We use the 'en_core_web_sm' model — a small English model trained on web text.
  "sm" = small (12 MB). There are also "md" (medium) and "lg" (large) versions
  with higher accuracy but much larger file sizes.

HOW TO INSTALL THE MODEL:
  Run this ONCE after installing requirements:
    python -m spacy download en_core_web_sm
"""

import re
import spacy

# ---------------------------------------------------------------------------
# Skills Vocabulary
# ---------------------------------------------------------------------------
# A curated set of technical and soft skills. In production, this list would
# come from a database or a dedicated skills taxonomy (like ESCO or O*NET).

TECHNICAL_SKILLS = {
    # Programming Languages
    "python", "java", "javascript", "typescript", "c++", "c#", "ruby", "go",
    "rust", "swift", "kotlin", "scala", "r", "matlab", "php", "sql", "bash",
    "powershell", "html", "css",

    # Frameworks & Libraries
    "react", "vue", "angular", "django", "flask", "fastapi", "spring", "node.js",
    "express", "tensorflow", "pytorch", "keras", "scikit-learn", "pandas",
    "numpy", "matplotlib", "seaborn", "opencv", "spacy", "nltk", "hugging face",

    # Databases
    "postgresql", "mysql", "mongodb", "redis", "sqlite", "oracle", "cassandra",
    "elasticsearch", "dynamodb", "firebase",

    # Cloud & DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "terraform",
    "ansible", "jenkins", "github actions", "ci/cd", "linux", "nginx",

    # Data & ML
    "machine learning", "deep learning", "nlp", "computer vision", "data analysis",
    "data visualization", "tableau", "power bi", "spark", "hadoop", "airflow",

    # Tools & Practices
    "git", "agile", "scrum", "jira", "rest api", "graphql", "microservices",
    "tdd", "oop", "figma", "photoshop",
}

SOFT_SKILLS = {
    "communication", "leadership", "teamwork", "problem solving", "critical thinking",
    "time management", "adaptability", "creativity", "collaboration", "mentoring",
    "presentation", "negotiation", "analytical", "detail-oriented", "motivated",
}

# Keywords that suggest a degree / academic qualification
QUALIFICATION_KEYWORDS = {
    "bachelor", "master", "phd", "doctorate", "bsc", "msc", "mba", "b.sc", "m.sc",
    "b.eng", "m.eng", "degree", "diploma", "certification", "certified", "graduate",
}

# Strong action verbs that recruiters look for in CVs
ACTION_VERBS = {
    "achieved", "built", "created", "designed", "developed", "drove", "engineered",
    "established", "executed", "generated", "implemented", "improved", "increased",
    "launched", "led", "managed", "optimised", "optimized", "oversaw", "pioneered",
    "produced", "reduced", "resolved", "streamlined", "transformed", "delivered",
    "coordinated", "spearheaded", "architected", "automated", "mentored", "trained",
}


# ---------------------------------------------------------------------------
# Load the spaCy model (loaded once when the module is first imported)
# ---------------------------------------------------------------------------
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    raise RuntimeError(
        "spaCy model not found. Please run:\n"
        "  python -m spacy download en_core_web_sm"
    )


# ---------------------------------------------------------------------------
# Main Analysis Function
# ---------------------------------------------------------------------------

def analyze_cv(cv_text: str) -> dict:
    """
    Run the full NLP analysis pipeline on a CV text string.

    Returns a dict with:
      - skills_found:        list of technical skills detected
      - soft_skills_found:   list of soft skills detected
      - qualifications:      list of degree/cert keywords found
      - action_verbs_found:  list of strong action verbs used
      - entities:            dict of named entities by type (ORG, DATE, etc.)
      - word_count:          total word count of the CV
      - sentence_count:      number of sentences
      - avg_sentence_length: average words per sentence
      - readability_note:    a simple plain-English comment on CV length/style
    """
    # Normalize text: lowercase for matching, but keep original for entities
    text_lower = cv_text.lower()

    # --- Run spaCy pipeline on original text ---
    doc = nlp(cv_text)

    # 1. Extract Named Entities
    #    spaCy labels them with types like ORG, DATE, PERSON, GPE (location), etc.
    entities = {}
    for ent in doc.ents:
        label = ent.label_
        if label not in entities:
            entities[label] = []
        if ent.text not in entities[label]:        # avoid duplicates
            entities[label].append(ent.text)

    # 2. Extract Technical Skills — simple substring matching against vocabulary
    skills_found = _find_keywords_in_text(text_lower, TECHNICAL_SKILLS)

    # 3. Extract Soft Skills
    soft_skills_found = _find_keywords_in_text(text_lower, SOFT_SKILLS)

    # 4. Extract Qualifications — look for degree keywords
    qualifications = _find_keywords_in_text(text_lower, QUALIFICATION_KEYWORDS)

    # 5. Find Action Verbs — check each token's lemma (base form) against our set
    #    e.g., "managed" → lemma "manage", but we store the original word
    action_verbs_found = []
    for token in doc:
        if token.pos_ == "VERB" and token.lemma_.lower() in ACTION_VERBS:
            word = token.text.lower()
            if word not in action_verbs_found:
                action_verbs_found.append(word)

    # 6. Basic stats
    words = [t for t in doc if not t.is_space]
    sentences = list(doc.sents)
    word_count = len(words)
    sentence_count = len(sentences)
    avg_sentence_length = round(word_count / max(sentence_count, 1), 1)

    # 7. Simple readability note (heuristic, not Flesch score)
    if word_count < 200:
        readability_note = "Your CV is quite short. Consider adding more detail about your experience and achievements."
    elif word_count > 1000:
        readability_note = "Your CV is quite long. Try to be more concise — recruiters spend ~7 seconds on a first scan."
    else:
        readability_note = "CV length looks good."

    return {
        "skills_found": sorted(skills_found),
        "soft_skills_found": sorted(soft_skills_found),
        "qualifications": sorted(qualifications),
        "action_verbs_found": sorted(action_verbs_found),
        "entities": entities,
        "word_count": word_count,
        "sentence_count": sentence_count,
        "avg_sentence_length": avg_sentence_length,
        "readability_note": readability_note,
    }


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def _find_keywords_in_text(text_lower: str, keyword_set: set) -> list:
    """
    Check which keywords from a set appear in the lowercased text.

    We use word-boundary-aware matching (\\b) to avoid false positives like
    matching "r" inside "react". Returns a list of matching keywords.
    """
    found = []
    for kw in keyword_set:
        # Escape special regex chars in the keyword (e.g. "c++", "node.js")
        escaped = re.escape(kw)
        # \\b = word boundary — ensures we match whole words/phrases
        pattern = r"\b" + escaped + r"\b"
        if re.search(pattern, text_lower):
            found.append(kw)
    return found
