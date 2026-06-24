/**
 * app.js
 * -------
 * Frontend JavaScript for the CV Analyzer.
 *
 * LEARNING NOTE — What this file does:
 *   1. On page load: fetch sample job descriptions from the Flask API
 *   2. Handle PDF drag-and-drop / file input → send to /api/analyze
 *   3. Send CV text + JD text to /api/analyze via the Fetch API
 *   4. Render the JSON response into the results UI (score ring, tags, suggestions)
 *   5. Collect feedback and POST it to /api/feedback
 *
 * Key JS concepts used:
 *   - async/await   : cleaner way to handle async operations (replaces .then chains)
 *   - Fetch API     : browser's built-in HTTP client (no jQuery needed)
 *   - FormData      : used to send multipart/form-data (for PDF upload)
 *   - CSS animations: the score ring is animated by changing SVG stroke-dashoffset
 */

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const API_BASE = "http://localhost:5000/api";

// Score ring circumference = 2πr = 2 * π * 55 ≈ 345.4
const RING_CIRCUMFERENCE = 345;

// ---------------------------------------------------------------------------
// DOM References
// ---------------------------------------------------------------------------

const btnAnalyze      = document.getElementById("btn-analyze");
const cvTextArea      = document.getElementById("cv-text");
const jdTextArea      = document.getElementById("jd-text");
const errorBanner     = document.getElementById("error-banner");
const resultsSection  = document.getElementById("results-section");
const uploadArea      = document.getElementById("upload-area");
const cvFileInput     = document.getElementById("cv-file-input");
const fileNameLabel   = document.getElementById("file-name-label");

// Feedback elements
const btnPositive     = document.getElementById("btn-positive");
const btnNegative     = document.getElementById("btn-negative");
const feedbackRow     = document.getElementById("feedback-comment-row");
const feedbackComment = document.getElementById("feedback-comment");
const btnSubmitFeedback = document.getElementById("btn-submit-feedback");
const feedbackSuccess = document.getElementById("feedback-success");

// Track last analysis result for feedback submission
let lastAnalysisResult = null;
let selectedFeedbackRating = null;
let uploadedPdfFile = null;  // holds the File object if user uploaded a PDF

// ---------------------------------------------------------------------------
// On Page Load
// ---------------------------------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
  loadSampleJobs();
  setupFileUpload();
  setupFeedback();

  btnAnalyze.addEventListener("click", handleAnalyze);
});

// ---------------------------------------------------------------------------
// 1. Load Sample Jobs from API
// ---------------------------------------------------------------------------

async function loadSampleJobs() {
  const container = document.getElementById("sample-jobs-container");

  try {
    const response = await fetch(`${API_BASE}/jobs`);
    if (!response.ok) throw new Error("Could not load sample jobs");

    const jobs = await response.json();
    container.innerHTML = "";  // clear "Loading..." text

    jobs.forEach(job => {
      const pill = document.createElement("button");
      pill.className = "sample-pill";
      pill.textContent = job.title;
      pill.setAttribute("aria-label", `Load sample job: ${job.title} at ${job.company}`);

      pill.addEventListener("click", async () => {
        // Fetch the full job description text and populate the textarea
        const res = await fetch(`${API_BASE}/jobs/${job.id}`);
        const fullJob = await res.json();
        jdTextArea.value = fullJob.description;

        // Highlight the selected pill
        document.querySelectorAll(".sample-pill").forEach(p => p.style.opacity = "0.6");
        pill.style.opacity = "1";
        pill.style.fontWeight = "700";
      });

      container.appendChild(pill);
    });

  } catch (err) {
    // If backend isn't running yet, show a graceful message
    container.innerHTML = `<span style="font-size:0.78rem;color:var(--text-muted)">
      ⚠️ Start the Flask backend to load sample jobs (python backend/app.py)
    </span>`;
  }
}

// ---------------------------------------------------------------------------
// 2. File Upload — PDF Drag & Drop
// ---------------------------------------------------------------------------

function setupFileUpload() {
  // Click on upload area → trigger file input
  uploadArea.addEventListener("click", () => cvFileInput.click());
  uploadArea.addEventListener("keydown", e => {
    if (e.key === "Enter" || e.key === " ") cvFileInput.click();
  });

  // File selected via dialog
  cvFileInput.addEventListener("change", e => {
    const file = e.target.files[0];
    if (file) handleFileSelected(file);
  });

  // Drag-and-drop events
  uploadArea.addEventListener("dragover", e => {
    e.preventDefault();
    uploadArea.classList.add("drag-over");
  });

  uploadArea.addEventListener("dragleave", () => {
    uploadArea.classList.remove("drag-over");
  });

  uploadArea.addEventListener("drop", e => {
    e.preventDefault();
    uploadArea.classList.remove("drag-over");
    const file = e.dataTransfer.files[0];
    if (file && file.type === "application/pdf") {
      handleFileSelected(file);
    } else {
      showError("Only PDF files are supported for upload.");
    }
  });
}

function handleFileSelected(file) {
  uploadedPdfFile = file;
  document.getElementById("upload-label").textContent = "✅ PDF selected";
  fileNameLabel.textContent = file.name;
  cvTextArea.value = "";  // clear text area since we'll use the file
  cvTextArea.placeholder = `Using PDF: ${file.name}\n(Clear the file to type manually)`;
}

// ---------------------------------------------------------------------------
// 3. Main Analysis Handler
// ---------------------------------------------------------------------------

async function handleAnalyze() {
  // --- Gather inputs ---
  const cvText = cvTextArea.value.trim();
  const jdText = jdTextArea.value.trim();

  // --- Basic client-side validation ---
  if (!uploadedPdfFile && !cvText) {
    showError("Please paste your CV text or upload a PDF.");
    return;
  }
  if (!jdText) {
    showError("Please paste a job description or select a sample.");
    return;
  }

  // --- Set loading state ---
  hideError();
  setLoading(true);
  scrollTo({ top: 0, behavior: "smooth" });

  try {
    let response;

    if (uploadedPdfFile) {
      // --- PDF upload path: use FormData (multipart) ---
      const formData = new FormData();
      formData.append("cv_file", uploadedPdfFile);
      formData.append("job_description", jdText);
      formData.append("job_title", getJobTitleFromJD(jdText));

      response = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        body: formData,
        // NOTE: Do NOT set Content-Type header when using FormData —
        // the browser sets it automatically with the correct boundary string.
      });
    } else {
      // --- Text paste path: send JSON ---
      response = await fetch(`${API_BASE}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          cv_text: cvText,
          job_description: jdText,
          job_title: getJobTitleFromJD(jdText),
        }),
      });
    }

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "Analysis failed. Please try again.");
    }

    // --- Store result for feedback ---
    lastAnalysisResult = data;

    // --- Render results ---
    renderResults(data);

  } catch (err) {
    if (err.name === "TypeError" && err.message.includes("fetch")) {
      showError("Cannot connect to backend. Make sure Flask is running:\n  python backend/app.py");
    } else {
      showError(err.message);
    }
  } finally {
    setLoading(false);
  }
}

// ---------------------------------------------------------------------------
// 4. Render Results
// ---------------------------------------------------------------------------

function renderResults(data) {
  // Show the results section with animation
  resultsSection.classList.add("visible");
  setTimeout(() => {
    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }, 100);

  // Score card
  const scoreCard = document.getElementById("score-card");
  const colorClass = data.score_color;

  scoreCard.className = `score-card ${colorClass}`;
  document.getElementById("score-job-title").textContent =
    `Match for: ${data.job_title || "Selected Role"}`;
  document.getElementById("score-interpretation").textContent = data.interpretation;

  // Animated score number
  animateNumber(document.getElementById("score-num"), 0, data.match_score, 1200);

  // Animated ring
  const ringFill = document.getElementById("score-ring-fill");
  ringFill.className = `score-ring-fill ${colorClass}`;
  const offset = RING_CIRCUMFERENCE - (data.match_score / 100) * RING_CIRCUMFERENCE;
  setTimeout(() => { ringFill.style.strokeDashoffset = offset; }, 100);

  // Score breakdown metadata
  const bd = data.ml.score_breakdown;
  document.getElementById("meta-algorithm").textContent = bd.algorithm;
  document.getElementById("meta-cv-terms").textContent  = bd.cv_unique_terms;
  document.getElementById("meta-jd-terms").textContent  = bd.jd_unique_terms;
  document.getElementById("meta-shared").textContent    = bd.shared_terms;

  // Matched / Missing keywords
  renderTagCloud("tags-matched", data.ml.matching_keywords, "tag-green");
  renderTagCloud("tags-missing",  data.ml.missing_keywords, "tag-red");
  document.getElementById("count-matched").textContent = data.ml.matching_keywords.length;
  document.getElementById("count-missing").textContent = data.ml.missing_keywords.length;

  // Technical & Soft Skills
  renderTagCloud("tags-skills", data.nlp.skills_found, "tag-blue");
  renderTagCloud("tags-soft",   data.nlp.soft_skills_found, "tag-purple");
  document.getElementById("count-skills").textContent = data.nlp.skills_found.length;
  document.getElementById("count-soft").textContent   = data.nlp.soft_skills_found.length;

  // Action verbs
  renderTagCloud("tags-verbs", data.nlp.action_verbs_found, "tag-orange");
  document.getElementById("count-verbs").textContent = data.nlp.action_verbs_found.length;

  // Named Entities (grouped by type)
  renderEntities(data.nlp.entities);

  // CV Statistics
  renderCvStats(data.nlp);

  // Suggestions
  renderSuggestions(data.suggestions);

  // Reset feedback UI
  resetFeedback();
}

// ---------------------------------------------------------------------------
// Render Helpers
// ---------------------------------------------------------------------------

function renderTagCloud(containerId, tags, colorClass) {
  const el = document.getElementById(containerId);
  if (!tags || tags.length === 0) {
    el.innerHTML = '<span class="empty-tags">None detected</span>';
    return;
  }
  el.innerHTML = tags.map(tag =>
    `<span class="tag ${colorClass}">${escapeHtml(tag)}</span>`
  ).join("");
}

function renderEntities(entities) {
  const container = document.getElementById("entities-container");
  const ENTITY_LABELS = {
    ORG:     "🏢 Organisations",
    DATE:    "📅 Dates",
    PERSON:  "👤 People",
    GPE:     "📍 Locations",
    MONEY:   "💰 Money",
    PERCENT: "📊 Percentages",
    PRODUCT: "📦 Products",
  };

  const keys = Object.keys(entities).filter(k => entities[k].length > 0);

  if (keys.length === 0) {
    container.innerHTML = '<span class="empty-tags">No named entities detected</span>';
    return;
  }

  container.innerHTML = keys.map(key => {
    const label = ENTITY_LABELS[key] || key;
    const tags = entities[key].slice(0, 6);  // cap at 6 per type
    return `
      <div class="entity-group">
        <div class="entity-label">${label}</div>
        <div class="tag-cloud">
          ${tags.map(t => `<span class="tag tag-cyan">${escapeHtml(t)}</span>`).join("")}
        </div>
      </div>
    `;
  }).join("");
}

function renderCvStats(nlp) {
  const container = document.getElementById("cv-stats");

  // Word count: ideal range 400–700, cap at 1000 for bar display
  const wordPct = Math.min(100, (nlp.word_count / 700) * 100);
  // Action verbs: 5 is good, cap at 10
  const verbPct = Math.min(100, (nlp.action_verbs_found.length / 8) * 100);
  // Skills: 10 is excellent
  const skillPct = Math.min(100, (nlp.skills_found.length / 10) * 100);

  container.innerHTML = `
    <div class="stat-bar-item">
      <label>Word Count <span>${nlp.word_count} words</span></label>
      <div class="stat-bar-track">
        <div class="stat-bar-fill" style="width:0%;background:var(--grad-blue)"
             data-target="${wordPct.toFixed(0)}"></div>
      </div>
    </div>
    <div class="stat-bar-item">
      <label>Action Verbs <span>${nlp.action_verbs_found.length} detected</span></label>
      <div class="stat-bar-track">
        <div class="stat-bar-fill" style="width:0%;background:var(--grad-green)"
             data-target="${verbPct.toFixed(0)}"></div>
      </div>
    </div>
    <div class="stat-bar-item">
      <label>Technical Skills <span>${nlp.skills_found.length} detected</span></label>
      <div class="stat-bar-track">
        <div class="stat-bar-fill" style="width:0%;background:var(--grad-orange)"
             data-target="${skillPct.toFixed(0)}"></div>
      </div>
    </div>
  `;

  // Animate bars after render
  requestAnimationFrame(() => {
    container.querySelectorAll(".stat-bar-fill").forEach(bar => {
      const target = bar.getAttribute("data-target");
      setTimeout(() => { bar.style.width = `${target}%`; }, 200);
    });
  });

  document.getElementById("readability-note").textContent = `💬 ${nlp.readability_note}`;
}

function renderSuggestions(suggestions) {
  const list = document.getElementById("suggestions-list");
  list.innerHTML = suggestions.map((s, i) => `
    <div class="suggestion-item" style="--i:${i}">
      <div class="suggestion-num">${i + 1}</div>
      <p class="suggestion-text">${escapeHtml(s)}</p>
    </div>
  `).join("");
}

// ---------------------------------------------------------------------------
// 5. Feedback
// ---------------------------------------------------------------------------

function setupFeedback() {
  btnPositive.addEventListener("click", () => selectRating("positive"));
  btnNegative.addEventListener("click", () => selectRating("negative"));
  btnSubmitFeedback.addEventListener("click", submitFeedback);
}

function selectRating(rating) {
  selectedFeedbackRating = rating;
  btnPositive.classList.toggle("selected", rating === "positive");
  btnNegative.classList.toggle("selected", rating === "negative");
  feedbackRow.style.display = "flex";
}

async function submitFeedback() {
  if (!lastAnalysisResult || !selectedFeedbackRating) return;

  // Gather the data for the POST request
  const payload = {
    cv_snippet:  (cvTextArea.value || "PDF upload").slice(0, 300),
    job_title:   lastAnalysisResult.job_title || "Unknown",
    score:       lastAnalysisResult.match_score,
    rating:      selectedFeedbackRating,
    comment:     feedbackComment.value.trim(),
  };

  try {
    const res = await fetch(`${API_BASE}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (res.ok) {
      feedbackSuccess.style.display = "block";
      feedbackRow.style.display = "none";
      btnPositive.disabled = true;
      btnNegative.disabled = true;
    }
  } catch {
    // Silently fail — feedback isn't critical
    feedbackSuccess.textContent = "⚠️ Could not save feedback (backend not running?)";
    feedbackSuccess.style.display = "block";
  }
}

function resetFeedback() {
  selectedFeedbackRating = null;
  btnPositive.classList.remove("selected");
  btnNegative.classList.remove("selected");
  btnPositive.disabled = false;
  btnNegative.disabled = false;
  feedbackRow.style.display = "none";
  feedbackSuccess.style.display = "none";
  feedbackComment.value = "";
  feedbackSuccess.textContent = "✅ Thank you! Feedback saved as training data.";
}

// ---------------------------------------------------------------------------
// Utility Functions
// ---------------------------------------------------------------------------

/**
 * Animate a number from `start` to `end` over `duration` ms.
 * Uses requestAnimationFrame for smooth 60fps animation.
 */
function animateNumber(el, start, end, duration) {
  const startTime = performance.now();
  function step(currentTime) {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);
    // Ease-out cubic: progress starts fast, slows toward end
    const eased = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(start + (end - start) * eased);
    if (progress < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

/**
 * Safely escape HTML to prevent XSS.
 * Always escape user-generated content before inserting into the DOM!
 */
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Try to extract a job title from the first line of the JD text. */
function getJobTitleFromJD(jdText) {
  const firstLine = jdText.split("\n")[0].trim();
  return firstLine.length > 0 && firstLine.length < 80 ? firstLine : "Selected Role";
}

function setLoading(isLoading) {
  btnAnalyze.classList.toggle("loading", isLoading);
  btnAnalyze.disabled = isLoading;
}

function showError(msg) {
  errorBanner.textContent = `⚠️ ${msg}`;
  errorBanner.style.display = "block";
  errorBanner.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function hideError() {
  errorBanner.style.display = "none";
}
