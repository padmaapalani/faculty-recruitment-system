"""
Local AI Evaluation Engine
Replaces Google Gemini API with local NLP/ML logic.
Uses: TF-IDF, cosine similarity, keyword matching, rule-based scoring.
No external API keys required.
"""

import re
import math
import logging
from collections import Counter

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# DEPARTMENT JOB DESCRIPTIONS
# ─────────────────────────────────────────────
JOB_DESCRIPTIONS = {
    "it": {
        "keywords": ["information technology", "python", "java", "networking", "sql", "database",
                     "web technologies", "cloud computing", "programming", "software", "linux",
                     "php", "javascript", "html", "css", "security", "network"],
        "research_keywords": ["publication", "journal", "research", "paper", "conference", "ieee",
                               "springer", "elsevier", "phd", "thesis", "project"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty",
                               "course", "curriculum", "student", "lab", "classroom", "mentor"],
        "required_degree": ["phd", "m.e", "m.tech", "information technology", "computer science"],
    },
    "cse": {
        "keywords": ["computer science", "ai", "machine learning", "data science", "cloud computing",
                     "python", "java", "algorithms", "data structures", "deep learning", "nlp",
                     "neural network", "software engineering", "operating system", "compiler"],
        "research_keywords": ["publication", "journal", "research", "paper", "conference", "ieee",
                               "phd", "thesis", "arxiv", "machine learning", "ai"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty",
                               "course", "curriculum", "student", "lab"],
        "required_degree": ["phd", "m.e", "m.tech", "computer science", "cse"],
    },
    "civil": {
        "keywords": ["civil engineering", "structural", "geotechnical", "transportation",
                     "autocad", "construction", "concrete", "foundation", "surveying",
                     "environmental", "water resources", "soil mechanics"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "structural analysis", "geotechnical", "conference"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.e", "m.tech", "civil engineering"],
    },
    "mech": {
        "keywords": ["mechanical engineering", "cad", "cam", "thermal", "manufacturing",
                     "solidworks", "ansys", "thermodynamics", "fluid mechanics", "robotics",
                     "automation", "design", "materials"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "conference", "design", "manufacturing"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.e", "m.tech", "mechanical engineering"],
    },
    "ece": {
        "keywords": ["electronics", "communication", "vlsi", "embedded systems", "verilog",
                     "matlab", "signal processing", "communication systems", "microcontroller",
                     "arduino", "fpga", "analog", "digital"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "conference", "vlsi", "signal"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.e", "m.tech", "electronics", "communication", "ece"],
    },
    "eee": {
        "keywords": ["electrical", "power systems", "control systems", "electrical machines",
                     "matlab", "simulink", "power electronics", "drives", "plc", "scada"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "conference", "power", "control"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.e", "m.tech", "electrical engineering", "eee"],
    },
    "aids": {
        "keywords": ["artificial intelligence", "data science", "machine learning", "deep learning",
                     "nlp", "python", "tensorflow", "pytorch", "neural network", "computer vision",
                     "data analysis", "statistics", "big data", "pandas", "scikit"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "conference", "ai", "ml", "deep learning"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.e", "m.tech", "ai", "data science", "computer science"],
    },
    "maths": {
        "keywords": ["mathematics", "algebra", "statistics", "calculus", "numerical methods",
                     "data analysis", "applied mathematics", "probability", "linear algebra",
                     "discrete mathematics", "graph theory"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "conference", "mathematical", "theorem"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.phil", "m.sc", "mathematics"],
    },
    "physics": {
        "keywords": ["physics", "quantum mechanics", "electromagnetics", "solid state",
                     "optics", "thermodynamics", "nuclear", "spectroscopy", "laboratory",
                     "condensed matter"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "conference", "quantum", "experimental"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.phil", "m.sc", "physics"],
    },
    "chemistry": {
        "keywords": ["chemistry", "organic", "inorganic", "physical chemistry", "analytical",
                     "spectroscopy", "laboratory", "polymer", "biochemistry", "synthesis"],
        "research_keywords": ["publication", "journal", "research", "paper", "phd", "thesis",
                               "conference", "synthesis", "analysis"],
        "teaching_keywords": ["teaching", "professor", "lecturer", "assistant professor", "faculty"],
        "required_degree": ["phd", "m.phil", "m.sc", "chemistry"],
    },
}


# ─────────────────────────────────────────────
# TEXT PREPROCESSING
# ─────────────────────────────────────────────
def preprocess_text(text: str) -> str:
    """Clean and normalize text for analysis."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def tokenize(text: str) -> list:
    """Tokenize text into words."""
    return preprocess_text(text).split()


# ─────────────────────────────────────────────
# TF-IDF COSINE SIMILARITY
# ─────────────────────────────────────────────
def compute_tfidf(text: str, corpus_words: list) -> dict:
    """Compute TF-IDF vector for a document."""
    tokens = tokenize(text)
    tf = Counter(tokens)
    total = len(tokens) if tokens else 1

    tfidf = {}
    for word in corpus_words:
        tf_val = tf.get(word, 0) / total
        # Simple IDF - words in JD have weight 1
        idf = 1.0
        tfidf[word] = tf_val * idf
    return tfidf


def cosine_similarity(vec1: dict, vec2: dict) -> float:
    """Compute cosine similarity between two TF-IDF vectors."""
    keys = set(vec1.keys()) | set(vec2.keys())
    dot = sum(vec1.get(k, 0) * vec2.get(k, 0) for k in keys)
    mag1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
    mag2 = math.sqrt(sum(v ** 2 for v in vec2.values()))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot / (mag1 * mag2)


def semantic_similarity_score(resume_text: str, jd_keywords: list) -> float:
    """
    Calculate semantic similarity between resume and job description
    using TF-IDF cosine similarity. Returns 0-100.
    """
    jd_text = " ".join(jd_keywords)
    corpus_words = list(set(tokenize(jd_text) + tokenize(resume_text)))

    vec_resume = compute_tfidf(resume_text, corpus_words)
    vec_jd = compute_tfidf(jd_text, corpus_words)

    sim = cosine_similarity(vec_resume, vec_jd)
    return round(sim * 100, 2)


# ─────────────────────────────────────────────
# KEYWORD MATCHING SCORES
# ─────────────────────────────────────────────
def keyword_match_score(resume_text: str, keywords: list) -> float:
    """
    Count how many keywords from the list appear in the resume.
    Returns score 0-100.
    """
    if not keywords:
        return 0.0
    resume_lower = preprocess_text(resume_text)
    matches = sum(1 for kw in keywords if kw.lower() in resume_lower)
    return round((matches / len(keywords)) * 100, 2)


# ─────────────────────────────────────────────
# RULE-BASED SCORING HELPERS
# ─────────────────────────────────────────────
RESEARCH_STRONG = [
    "scopus", "web of science", "sci indexed", "ieee transactions",
    "multiple publications", "several publications", "h-index",
    "international journal", "national journal", "springer", "elsevier",
]

RESEARCH_MODERATE = [
    "publication", "journal", "conference paper", "research paper",
    "presented paper", "published", "phd", "doctoral",
]

RESEARCH_WEAK = [
    "research interest", "research area", "currently pursuing phd",
    "thesis submitted",
]

TEACHING_STRONG = [
    "professor", "assistant professor", "associate professor",
    "10 years", "8 years", "15 years", "extensive teaching",
    "curriculum design", "course coordinator",
]

TEACHING_MODERATE = [
    "teaching experience", "teaching assistant", "lecturer",
    "faculty", "instructor", "years of teaching",
]

TEACHING_WEAK = [
    "guest lecturer", "seminar", "workshop",
]

DEGREE_BONUS = {
    "phd": 15,
    "ph.d": 15,
    "doctorate": 15,
    "m.phil": 8,
    "m.tech": 5,
    "m.e": 5,
    "m.sc": 5,
}


def research_score_rule_based(resume_text: str) -> float:
    """Rule-based research score from 0-100."""
    text = resume_text.lower()
    score = 10  # baseline

    if any(kw in text for kw in RESEARCH_STRONG):
        score = 85
    elif any(kw in text for kw in RESEARCH_MODERATE):
        score = 60
    elif any(kw in text for kw in RESEARCH_WEAK):
        score = 35

    # Count publications by looking for patterns like "3 publications"
    pub_count_match = re.search(r'(\d+)\s+(?:international\s+)?publications?', text)
    if pub_count_match:
        count = int(pub_count_match.group(1))
        if count >= 5:
            score = max(score, 80)
        elif count >= 3:
            score = max(score, 65)
        elif count >= 1:
            score = max(score, 50)

    return min(score, 100)


def teaching_score_rule_based(resume_text: str) -> float:
    """Rule-based teaching score from 0-100."""
    text = resume_text.lower()
    score = 10  # baseline

    if any(kw in text for kw in TEACHING_STRONG):
        score = 82
    elif any(kw in text for kw in TEACHING_MODERATE):
        score = 60
    elif any(kw in text for kw in TEACHING_WEAK):
        score = 35

    # Check for years of experience
    years_match = re.search(r'(\d+)\s+years?\s+(?:of\s+)?(?:teaching|experience)', text)
    if years_match:
        years = int(years_match.group(1))
        if years >= 10:
            score = max(score, 85)
        elif years >= 5:
            score = max(score, 70)
        elif years >= 2:
            score = max(score, 55)

    return min(score, 100)


def degree_bonus(resume_text: str) -> float:
    """Return a degree qualification bonus score."""
    text = resume_text.lower()
    for degree, bonus in DEGREE_BONUS.items():
        if degree in text:
            return bonus
    return 0


# ─────────────────────────────────────────────
# SUMMARY GENERATION
# ─────────────────────────────────────────────
def generate_research_summary(resume_text: str, research_score: float) -> str:
    """Generate a human-readable research summary."""
    text = resume_text.lower()

    if research_score >= 75:
        pub_indicator = "multiple publications or strong research output"
        if any(kw in text for kw in ["scopus", "ieee", "springer", "elsevier"]):
            pub_indicator = "publications in reputed indexed journals"
        return (f"The candidate demonstrates strong research credentials with {pub_indicator}. "
                f"Research background is well-aligned with academic faculty requirements.")
    elif research_score >= 50:
        return ("The candidate shows moderate research activity with some publications or "
                "conference presentations. Research experience is adequate for faculty consideration.")
    elif research_score >= 30:
        return ("The candidate has limited research output with a few mentions of research interests "
                "or thesis work. Research profile needs further development for senior faculty roles.")
    else:
        return ("The candidate has minimal or no documented research output. "
                "No publications or research papers were identified in the resume.")


def generate_teaching_summary(resume_text: str, teaching_score: float) -> str:
    """Generate a human-readable teaching summary."""
    text = resume_text.lower()

    if teaching_score >= 75:
        return ("The candidate has extensive teaching experience as a faculty member or professor. "
                "Teaching background strongly aligns with the requirements for this role.")
    elif teaching_score >= 50:
        return ("The candidate has demonstrated teaching experience including classroom instruction "
                "or laboratory supervision. Teaching credentials meet baseline requirements.")
    elif teaching_score >= 30:
        return ("The candidate has limited teaching exposure through workshops, seminars, or "
                "teaching assistantships. Direct teaching experience is minimal.")
    else:
        return ("No significant teaching experience was identified in the resume. "
                "The candidate lacks documented classroom or faculty-level teaching background.")


def generate_overall_summary(
    resume_text: str,
    semantic_score: float,
    research_score: float,
    teaching_score: float,
    shortlist: str,
    department: str
) -> str:
    """Generate a combined overall evaluation summary."""
    dept_name = department.upper() if department else "the applied"
    strengths = []
    weaknesses = []

    if semantic_score >= 60:
        strengths.append("strong domain keyword alignment")
    else:
        weaknesses.append("limited domain keyword coverage")

    if research_score >= 60:
        strengths.append("good research credentials")
    else:
        weaknesses.append("insufficient research output")

    if teaching_score >= 60:
        strengths.append("solid teaching experience")
    else:
        weaknesses.append("limited teaching background")

    s_str = ", ".join(strengths) if strengths else "some relevant experience"
    w_str = ", ".join(weaknesses) if weaknesses else "no major weaknesses"

    verdict = "recommended for shortlisting" if shortlist == "Yes" else "not recommended at this stage"

    return (
        f"This candidate applied for the {dept_name} department faculty position. "
        f"Strengths include: {s_str}. Areas of concern: {w_str}. "
        f"Based on automated local evaluation, the candidate is {verdict}."
    )


# ─────────────────────────────────────────────
# MAIN EVALUATION FUNCTION
# ─────────────────────────────────────────────
def evaluate_resume(resume_text: str, department: str) -> dict:
    """
    Full local AI evaluation of a resume.

    Returns:
        dict with semantic_score, research_score, teaching_score,
        research_summary, teaching_summary, overall_summary, shortlist
    """
    try:
        dept = department.lower().strip()
        jd_config = JOB_DESCRIPTIONS.get(dept, {
            "keywords": ["teaching", "research", "academic", "faculty"],
            "research_keywords": ["publication", "journal", "research", "phd"],
            "teaching_keywords": ["teaching", "professor", "lecturer", "faculty"],
            "required_degree": ["phd", "m.tech", "m.sc"],
        })

        resume_clean = preprocess_text(resume_text)

        # ── Semantic Similarity (TF-IDF cosine) ──
        tfidf_sim = semantic_similarity_score(resume_clean, jd_config["keywords"])

        # ── Keyword Match Scores ──
        domain_kw_score = keyword_match_score(resume_clean, jd_config["keywords"])
        research_kw_score = keyword_match_score(resume_clean, jd_config["research_keywords"])
        teaching_kw_score = keyword_match_score(resume_clean, jd_config["teaching_keywords"])

        # ── Rule-Based Scores ──
        research_rule = research_score_rule_based(resume_clean)
        teaching_rule = teaching_score_rule_based(resume_clean)

        # ── Degree Bonus ──
        deg_bonus = degree_bonus(resume_clean)

        # ── Composite Scores ──
        research_score = round(
            0.5 * research_rule +
            0.4 * min(research_kw_score * 2, 100) +
            0.1 * deg_bonus,
            2
        )
        teaching_score = round(
            0.6 * teaching_rule +
            0.4 * min(teaching_kw_score * 2, 100),
            2
        )

        # Clamp to 100
        research_score = min(research_score, 100)
        teaching_score = min(teaching_score, 100)

        # ── Final Semantic Score ──
        semantic_score = round(
            0.4 * tfidf_sim +
            0.3 * domain_kw_score +
            0.2 * teaching_score +
            0.1 * research_score,
            2
        )
        semantic_score = min(semantic_score, 100)

        # ── Shortlist Decision ──
        shortlist = "Yes" if (
            semantic_score >= 35 or
            (research_score >= 50 and teaching_score >= 45)
        ) else "No"

        # ── Summaries ──
        research_summary = generate_research_summary(resume_clean, research_score)
        teaching_summary = generate_teaching_summary(resume_clean, teaching_score)
        overall_summary = generate_overall_summary(
            resume_clean, semantic_score, research_score, teaching_score,
            shortlist, department
        )

        logger.info(
            f"[AI Engine] dept={dept} semantic={semantic_score} "
            f"research={research_score} teaching={teaching_score} shortlist={shortlist}"
        )

        return {
            "semantic_score": semantic_score,
            "research_score": research_score,
            "teaching_score": teaching_score,
            "research_summary": research_summary,
            "teaching_summary": teaching_summary,
            "overall_summary": overall_summary,
            "shortlist": shortlist,
        }

    except Exception as e:
        logger.error(f"[AI Engine] Evaluation failed: {e}")
        return {
            "semantic_score": 40.0,
            "research_score": 30.0,
            "teaching_score": 30.0,
            "research_summary": "Evaluation could not be completed. Manual review recommended.",
            "teaching_summary": "Evaluation could not be completed. Manual review recommended.",
            "overall_summary": "Automated evaluation encountered an error. Please review this candidate manually.",
            "shortlist": "No",
        }
