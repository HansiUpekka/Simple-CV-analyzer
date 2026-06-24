"""
feedback_store.py
-----------------
Handles saving and retrieving user feedback.

LEARNING NOTE:
  This is a very simple "feedback loop" — we store the user's rating and comment
  alongside the CV/JD text and analysis score. In a real ML system, you would:

  1. Collect thousands of these feedback records as labeled training data.
  2. Train a classification model: (cv_text, jd_text) → quality_score.
  3. Periodically retrain as new feedback arrives.

  Here we just store the data and show past similar results, which demonstrates
  the concept without needing a full training pipeline.
"""

import json
import os
from datetime import datetime

# Path to the JSON file that stores all feedback entries
FEEDBACK_FILE = os.path.join(os.path.dirname(__file__), "feedback.json")


def _load_all() -> list[dict]:
    """Load all feedback entries from the JSON file."""
    if not os.path.exists(FEEDBACK_FILE):
        return []
    with open(FEEDBACK_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def _save_all(entries: list[dict]) -> None:
    """Overwrite the JSON file with the updated list of feedback entries."""
    with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def save_feedback(cv_snippet: str, job_title: str, score: float,
                  rating: str, comment: str = "") -> dict:
    """
    Save a single feedback entry.

    Args:
        cv_snippet:  First 300 characters of the CV (for display, not storage of full text).
        job_title:   The job title that was analysed against.
        score:       The match score (0–100) produced by the ML scorer.
        rating:      "positive" or "negative" (thumbs up / thumbs down).
        comment:     Optional free-text comment from the user.

    Returns:
        The saved feedback entry as a dict.
    """
    entries = _load_all()

    entry = {
        "id": len(entries) + 1,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "cv_snippet": cv_snippet[:300],   # store only a snippet, not the full CV
        "job_title": job_title,
        "score": round(score, 2),
        "rating": rating,
        "comment": comment,
    }

    entries.append(entry)
    _save_all(entries)
    return entry


def get_recent_feedback(limit: int = 5) -> list[dict]:
    """Return the most recent `limit` feedback entries (newest first)."""
    entries = _load_all()
    return list(reversed(entries))[:limit]


def get_feedback_stats() -> dict:
    """
    Compute simple statistics from all feedback entries.

    Returns a dict with:
      - total:          total number of feedback records
      - positive_count: how many thumbs-up
      - negative_count: how many thumbs-down
      - avg_score:      average match score across all records
    """
    entries = _load_all()
    if not entries:
        return {"total": 0, "positive_count": 0, "negative_count": 0, "avg_score": 0}

    positive = sum(1 for e in entries if e.get("rating") == "positive")
    negative = sum(1 for e in entries if e.get("rating") == "negative")
    avg_score = sum(e.get("score", 0) for e in entries) / len(entries)

    return {
        "total": len(entries),
        "positive_count": positive,
        "negative_count": negative,
        "avg_score": round(avg_score, 2),
    }
