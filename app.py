"""
Faculty AI Recruitment System - Main Application
Flask backend refactored for production deployment on Render.

Features:
- Local AI evaluation (no external API keys)
- Secure file uploads
- Proper error handling and logging
- Environment variable-based configuration
- Production-safe email with SMTP fallback
"""

import sqlite3
import os
import calendar
import logging
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect,
    session, url_for, flash, send_from_directory
)
from dotenv import load_dotenv

# ── Load environment variables from .env (ignored in production if env vars are set) ──
load_dotenv()

# ── Local modules ──
from utils.db import init_db, get_db
from utils.file_utils import save_resume, extract_resume_text
from services.ai_engine import evaluate_resume
from services.email_service import send_shortlist_email, send_rejection_email

# ─────────────────────────────────────────────
# APP CONFIGURATION
# ─────────────────────────────────────────────
app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY", "fallback-insecure-key-change-in-production")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5MB upload limit
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# ── Logging configuration ──
log_level = logging.DEBUG if os.getenv("FLASK_DEBUG", "false").lower() == "true" else logging.INFO
logging.basicConfig(
    level=log_level,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)

# ── Initialize database on startup ──
with app.app_context():
    init_db()

# ─────────────────────────────────────────────
# DEPARTMENT CONFIGURATION
# ─────────────────────────────────────────────
DEPARTMENTS = {
    "it": {
        "title": "Information Technology Faculty",
        "description": (
            "- PhD/M.E/M.Tech in Information Technology\n"
            "- Experience in programming (Python/Java), networking, databases (SQL)\n"
            "- Knowledge in Web Technologies, Cloud Computing\n"
            "- Teaching experience and research publications preferred"
        ),
    },
    "cse": {
        "title": "Computer Science Faculty",
        "description": (
            "- PhD/M.E/M.Tech in Computer Science\n"
            "- Strong knowledge in AI, Machine Learning, Data Science, Cloud Computing\n"
            "- Programming skills in Python/Java, Data Structures and Algorithms\n"
            "- Teaching experience and research publications preferred"
        ),
    },
    "civil": {
        "title": "Civil Engineering Faculty",
        "description": (
            "- PhD/M.E/M.Tech in Civil Engineering\n"
            "- Expertise in Structural Engineering, Geotechnical, Transportation Engineering\n"
            "- Knowledge in AutoCAD, Construction Management\n"
            "- Teaching experience and research publications preferred"
        ),
    },
    "mech": {
        "title": "Mechanical Engineering Faculty",
        "description": (
            "- PhD/M.E/M.Tech in Mechanical Engineering\n"
            "- Knowledge in CAD/CAM, Thermal Engineering, Manufacturing Processes\n"
            "- Familiarity with tools like SolidWorks/ANSYS\n"
            "- Teaching experience and research publications preferred"
        ),
    },
    "ece": {
        "title": "Electronics & Communication Faculty",
        "description": (
            "- PhD/M.E/M.Tech in Electronics & Communication Engineering\n"
            "- Knowledge in VLSI, Embedded Systems, Communication Systems\n"
            "- Programming skills in MATLAB, Verilog, or C\n"
            "- Teaching experience and research publications preferred"
        ),
    },
    "eee": {
        "title": "Electrical & Electronics Faculty",
        "description": (
            "- PhD/M.E/M.Tech in Electrical Engineering\n"
            "- Knowledge in Power Systems, Control Systems, Electrical Machines\n"
            "- Familiarity with MATLAB/Simulink\n"
            "- Teaching experience preferred"
        ),
    },
    "aids": {
        "title": "Artificial Intelligence & Data Science Faculty",
        "description": (
            "- PhD/M.E/M.Tech in AI, Data Science, or Computer Science\n"
            "- Strong knowledge in Machine Learning, Deep Learning, NLP\n"
            "- Programming skills in Python, TensorFlow, PyTorch\n"
            "- Research publications preferred"
        ),
    },
    "maths": {
        "title": "Mathematics Faculty",
        "description": (
            "- PhD / M.Phil / M.Sc in Mathematics\n"
            "- Expertise in Applied Mathematics, Algebra, Statistics\n"
            "- Knowledge in Numerical Methods and Data Analysis\n"
            "- Teaching experience preferred"
        ),
    },
    "physics": {
        "title": "Physics Faculty",
        "description": (
            "- PhD / M.Phil / M.Sc in Physics\n"
            "- Knowledge in Quantum Mechanics, Electromagnetics, Solid State Physics\n"
            "- Experience in research and laboratory work preferred"
        ),
    },
    "chemistry": {
        "title": "Chemistry Faculty",
        "description": (
            "- PhD / M.Phil / M.Sc in Chemistry\n"
            "- Knowledge in Organic, Inorganic, Physical Chemistry\n"
            "- Experience in laboratory techniques and research publications preferred"
        ),
    },
}


# ─────────────────────────────────────────────
# ERROR HANDLERS
# ─────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template("index.html"), 404


@app.errorhandler(413)
def file_too_large(e):
    flash("File too large. Maximum size is 5MB.", "error")
    return redirect(request.referrer or url_for("openings")), 413

@app.errorhandler(500)
def internal_error(e):
    return f"Internal Server Error: {e}", 500

# ─────────────────────────────────────────────
# SHORTLIST ROUTE
# ─────────────────────────────────────────────
@app.route("/shortlist/<int:candidate_id>")
def shortlist_candidate(candidate_id):

    conn = sqlite3.connect("recruitment.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM candidates WHERE id=?",
        (candidate_id,)
    )

    candidate = cursor.fetchone()

    if candidate:

        # send email
        send_shortlist_email(
            candidate["name"],
            candidate["email"],
            candidate["post"]
        )

        # update status
        cursor.execute(
            "UPDATE candidates SET status=? WHERE id=?",
            ("Shortlisted", candidate_id)
        )

        conn.commit()

    conn.close()

    return redirect(url_for("admin_dashboard"))

# ─────────────────────────────────────────────
# REJECTION ROUTE
# ─────────────────────────────────────────────

@app.route("/reject/<int:candidate_id>")
def reject_candidate(candidate_id):

    conn = sqlite3.connect("recruitment.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM candidates WHERE id=?",
        (candidate_id,)
    )

    candidate = cursor.fetchone()

    if candidate:

        # send rejection email
        send_rejection_email(
            candidate["name"],
            candidate["email"],
            candidate["post"]
        )

        # update status
        cursor.execute(
            "UPDATE candidates SET status=? WHERE id=?",
            ("Rejected", candidate_id)
        )

        conn.commit()

    conn.close()

    return redirect(url_for("admin_dashboard"))
# ─────────────────────────────────────────────
# STATIC FILES
# ─────────────────────────────────────────────
from flask import send_from_directory
import os

@app.route("/resume/<path:filename>")
def serve_resume(filename):
    resume_folder = os.path.join(app.root_path, "static", "resumes")
    return send_from_directory(resume_folder, filename)

# ─────────────────────────────────────────────
# PUBLIC ROUTES
# ─────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/openings")
def openings():
    return render_template("openings.html")


@app.route("/apply/<dept>")
def apply(dept):
    dept_info = DEPARTMENTS.get(dept.lower())
    if not dept_info:
        flash("Invalid department selected.", "error")
        return redirect(url_for("openings"))

    return render_template(
        "apply.html",
        role_title=dept_info["title"],
        job_description=dept_info["description"],
        dept=dept.lower()
    )


# ─────────────────────────────────────────────
# FORM SUBMISSION & RESUME EVALUATION
# ─────────────────────────────────────────────
@app.route("/evaluate", methods=["POST"])
def evaluate():
    """
    Handle faculty application form submission.
    Saves resume, runs local AI evaluation, stores in DB.
    """
    # ── Input validation ──
    required_fields = ["name", "email", "phone", "gender", "post", "department"]
    for field in required_fields:
        if not request.form.get(field, "").strip():
            flash(f"Field '{field}' is required.", "error")
            return redirect(request.referrer or url_for("openings"))

    name = request.form["name"].strip()
    email = request.form["email"].strip().lower()
    phone = request.form["phone"].strip()
    gender = request.form["gender"].strip()
    post = request.form["post"].strip()
    department = request.form["department"].strip().lower()
    job_description = request.form.get("job_description", "").strip()

    # ── Basic email format check ──
    if "@" not in email or "." not in email.split("@")[-1]:
        flash("Please enter a valid email address.", "error")
        return redirect(request.referrer or url_for("openings"))

    # ── File upload ──
    file = request.files.get("resume")
    success, resume_path, error_msg = save_resume(file, name)
    if not success:
        flash(f"Resume upload failed: {error_msg}", "error")
        return redirect(request.referrer or url_for("openings"))

    # ── Extract text from PDF ──
    ok, resume_text = extract_resume_text(resume_path)
    if not ok or not resume_text.strip():
        logger.warning(f"[Evaluate] Empty resume text for {name}. Using minimal fallback.")
        resume_text = f"{name} {department} faculty application"

    # ── Local AI Evaluation ──
    try:
        result = evaluate_resume(resume_text, department)
    except Exception as e:
        logger.error(f"[Evaluate] AI engine error for {name}: {e}")
        result = {
            "semantic_score": 40.0,
            "research_score": 30.0,
            "teaching_score": 30.0,
            "research_summary": "Automated evaluation unavailable.",
            "teaching_summary": "Automated evaluation unavailable.",
            "overall_summary": "Manual review required.",
            "shortlist": "No",
        }

    # ── Save to database ──
    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with get_db() as (conn, cursor):
            cursor.execute("""
            INSERT INTO candidates
            (name, email, phone, gender, department, post, resume_path,
             semantic_score, research_score, teaching_score, overall_summary,
             shortlist, status, created_at, updated_at, tech_time, psycho_time)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                name, email, phone, gender, department, post, resume_path,
                result["semantic_score"],
                result["research_score"],
                result["teaching_score"],
                result["overall_summary"],
                result["shortlist"],
                "Pending",
                now, now, 0, 0
            ))
    except Exception as e:
        logger.error(f"[Evaluate] DB insert failed for {name}: {e}")
        flash("Application submission failed due to a server error. Please try again.", "error")
        return redirect(request.referrer or url_for("openings"))

    logger.info(f"[Evaluate] Application submitted: {name} | dept={department} | shortlist={result['shortlist']}")

    return """
    <script>
    alert("Application submitted successfully! You will be contacted by email if shortlisted.");
    window.location.href = "/openings";
    </script>
    """


# ─────────────────────────────────────────────
# CANDIDATE LOGIN & TESTS
# ─────────────────────────────────────────────
@app.route("/candidate-login", methods=["GET", "POST"])
def candidate_login():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not name or not email:
            flash("Name and email are required.", "error")
            return render_template("candidate_login.html")

        try:
            with get_db() as (conn, cursor):
                cursor.execute("""
                SELECT id, name FROM candidates
                WHERE LOWER(email) = ? AND name = ?
                ORDER BY id DESC LIMIT 1
                """, (email, name))
                data = cursor.fetchone()
        except Exception as e:
            logger.error(f"[CandidateLogin] DB error: {e}")
            flash("Login failed. Please try again.", "error")
            return render_template("candidate_login.html")

        if data:
            session["candidate_id"] = data["id"]
            session["candidate_name"] = data["name"]
            return redirect(url_for("start_test", candidate_id=data["id"]))

        flash("Candidate not found. Please check your name and email.", "error")
        return render_template("candidate_login.html")

    return render_template("candidate_login.html")


@app.route("/test/<int:candidate_id>")
def start_test(candidate_id):
    if session.get("candidate_id") != candidate_id:
        flash("Please login to access the test.", "error")
        return redirect(url_for("candidate_login"))

    try:
        with get_db() as (conn, cursor):
            cursor.execute("SELECT department FROM candidates WHERE id=?", (candidate_id,))
            row = cursor.fetchone()
            if not row:
                flash("Candidate not found.", "error")
                return redirect(url_for("candidate_login"))

            dept = row["department"].lower()
            cursor.execute("""
            SELECT DISTINCT subject FROM questions
            WHERE department = ? AND type = 'technical'
            """, (dept,))
            subjects = cursor.fetchall()
    except Exception as e:
        logger.error(f"[StartTest] DB error: {e}")
        flash("Unable to load test. Please contact support.", "error")
        return redirect(url_for("candidate_login"))

    return render_template(
        "select_subject.html",
        subjects=subjects,
        candidate_id=candidate_id
    )


@app.route("/generate-test/<int:candidate_id>", methods=["POST"])
def generate_test(candidate_id):
    if session.get("candidate_id") != candidate_id:
        return redirect(url_for("candidate_login"))

    selected_subjects = request.form.getlist("subjects")
    if not selected_subjects:
        flash("Please select at least one subject.", "error")
        return redirect(url_for("start_test", candidate_id=candidate_id))

    try:
        with get_db() as (conn, cursor):
            cursor.execute("SELECT department FROM candidates WHERE id=?", (candidate_id,))
            row = cursor.fetchone()
            if not row:
                return redirect(url_for("candidate_login"))
            dept = row["department"].lower()

            questions = []
            for subject in selected_subjects:
                cursor.execute("""
                SELECT question, option1, option2, option3, option4, correct_option
                FROM questions
                WHERE subject = ? AND department = ?
                ORDER BY RANDOM() LIMIT 10
                """, (subject, dept))
                questions.extend(cursor.fetchall())
    except Exception as e:
        logger.error(f"[GenerateTest] DB error: {e}")
        flash("Failed to generate test. Please try again.", "error")
        return redirect(url_for("start_test", candidate_id=candidate_id))

    # Convert Row objects to plain lists for session storage
    session["test_questions"] = [list(q) for q in questions]

    return render_template(
        "test_page.html",
        questions=questions,
        candidate_id=candidate_id,
        name=session.get("candidate_name", "Candidate")
    )


@app.route("/submit-test/<int:candidate_id>", methods=["POST"])
def submit_test(candidate_id):
    if session.get("candidate_id") != candidate_id:
        return redirect(url_for("candidate_login"))

    questions = session.get("test_questions")
    if not questions:
        flash("Session expired. Please restart the test.", "error")
        return redirect(url_for("candidate_login"))

    score = 0
    for i, q in enumerate(questions):
        selected = request.form.get(f"q{i}")
        if selected and int(selected) == q[5]:
            score += 4  # 25 questions × 4 = 100

    tech_time = int(request.form.get("tech_time", 0))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with get_db() as (conn, cursor):
            cursor.execute("""
            UPDATE candidates
            SET interview_score = ?, tech_time = ?, updated_at = ?
            WHERE id = ?
            """, (score, tech_time, now, candidate_id))
    except Exception as e:
        logger.error(f"[SubmitTest] DB error: {e}")
        flash("Failed to save test results. Please contact support.", "error")
        return redirect(url_for("candidate_login"))

    session.pop("test_questions", None)

    return render_template("test_result.html", candidate_id=candidate_id)


# ─────────────────────────────────────────────
# PSYCHOMETRIC TEST
# ─────────────────────────────────────────────
@app.route("/psychometric/<int:candidate_id>")
def psychometric(candidate_id):
    try:
        with get_db() as (conn, cursor):
            cursor.execute("""
            SELECT question, option1, option2, option3, option4, correct_option
            FROM questions WHERE type = 'psychometric'
            """)
            rows = cursor.fetchall()
    except Exception as e:
        logger.error(f"[Psychometric] DB error: {e}")
        flash("Unable to load psychometric test.", "error")
        return redirect(url_for("candidate_login"))

    questions = [
        {
            "question": r["question"],
            "options": [r["option1"], r["option2"], r["option3"], r["option4"]],
            "answer_index": int(r["correct_option"]),
        }
        for r in rows
    ]

    return render_template(
        "psychometric.html",
        candidate_id=candidate_id,
        questions=questions
    )


@app.route("/submit_psychometric/<int:candidate_id>", methods=["POST"])
def submit_psychometric(candidate_id):

    try:
        with get_db() as (conn, cursor):

            cursor.execute("""
            SELECT question, option1, option2,
                   option3, option4, correct_option
            FROM questions
            WHERE type = 'psychometric'
            """)

            rows = cursor.fetchall()

    except Exception as e:

        logger.error(f"[SubmitPsychometric] DB fetch error: {e}")

        flash("Failed to submit psychometric test.", "error")

        return redirect(url_for("candidate_login"))

    questions = [
        {"answer_index": int(r["correct_option"])}
        for r in rows
    ]

    if not questions:

        flash(
            "No psychometric questions found. Please contact admin.",
            "error"
        )

        return redirect(url_for("candidate_login"))

    # ─────────────────────────────────────
    # SCORE CALCULATION
    # ─────────────────────────────────────

    score = 0

    for i, q in enumerate(questions):

        selected = request.form.get(f"q{i}", "-1")

        try:
            sel_int = int(selected)

        except ValueError:
            sel_int = -1

        correct = q["answer_index"]

        if sel_int == correct:
            score += 5

        elif abs(sel_int - correct) == 1:
            score += 3

        else:
            score += 1

    psycho_time = int(request.form.get("psycho_time", 0))

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ─────────────────────────────────────
    # SAVE SCORE + FETCH DATA
    # ─────────────────────────────────────

    try:

        with get_db() as (conn, cursor):

            # save psychometric score
            cursor.execute("""
            UPDATE candidates
            SET psychometric_score = ?,
                psycho_time = ?,
                updated_at = ?
            WHERE id = ?
            """, (
                score,
                psycho_time,
                now,
                candidate_id
            ))

            # fetch candidate data
            cursor.execute("""
            SELECT semantic_score,
                   interview_score,
                   psychometric_score,
                   name,
                   email,
                   post
            FROM candidates
            WHERE id = ?
            """, (candidate_id,))

            data = cursor.fetchone()

        # ─────────────────────────────────────
        # FINAL SCORE CALCULATION
        # ─────────────────────────────────────

        semantic_score = data["semantic_score"] or 0

        interview_score = data["interview_score"] or 0

        psychometric_score = data["psychometric_score"] or score

        final_score = round(
            0.4 * semantic_score +
            0.4 * interview_score +
            0.2 * psychometric_score,
            2
        )

        status = (
            "Selected"
            if final_score >= 50
            else "Rejected"
        )

        # ─────────────────────────────────────
        # UPDATE FINAL STATUS
        # ─────────────────────────────────────

        with get_db() as (conn, cursor):

            cursor.execute("""
            UPDATE candidates
            SET final_score = ?,
                status = ?
            WHERE id = ?
            """, (
                final_score,
                status,
                candidate_id
            ))

        # ─────────────────────────────────────
        # SEND EMAIL AUTOMATICALLY
        # ─────────────────────────────────────

        try:

            if status == "Selected":

                send_shortlist_email(
                    data["name"],
                    data["email"],
                    data["post"]
                )

                logger.info(
                    f"[Email] Shortlist email sent to "
                    f"{data['email']}"
                )

            else:

                send_rejection_email(
                    data["name"],
                    data["email"],
                    data["post"]
                )

                logger.info(
                    f"[Email] Rejection email sent to "
                    f"{data['email']}"
                )

        except Exception as e:

            logger.error(
                f"[Email] Failed sending email: {e}"
            )

    except Exception as e:

        logger.error(
            f"[SubmitPsychometric] DB update error: {e}"
        )

        flash("Error saving results.", "error")

        return redirect(url_for("candidate_login"))

    session.pop("psychometric", None)

    return render_template(
        "results.html",
        candidate_id=candidate_id,
        psychometric_completed=True
    )

# ─────────────────────────────────────────────
# CANDIDATE REPORT
# ─────────────────────────────────────────────
@app.route("/report/<int:candidate_id>")
def view_report(candidate_id):
    try:
        with get_db() as (conn, cursor):
            cursor.execute("""
            SELECT name, email, department, post,
                   semantic_score, interview_score, psychometric_score,
                   final_score, tech_time, psycho_time
            FROM candidates WHERE id = ?
            """, (candidate_id,))
            data = cursor.fetchone()
    except Exception as e:
        logger.error(f"[ViewReport] DB error: {e}")
        return "Unable to load report.", 500

    if not data:
        return "Candidate not found.", 404

    def fmt_time(seconds):
        if not seconds:
            return "0m 0s"
        m, s = divmod(int(seconds), 60)
        return f"{m}m {s}s"

    psycho_score = data["psychometric_score"] or 0
    if psycho_score >= 90:
        interpretation = "Highly Suitable for Professor Role"
        bg_color, text_color = "#e6f4ea", "#1e7e34"
    elif psycho_score >= 70:
        interpretation = "Suitable with Good Institutional Awareness"
        bg_color, text_color = "#e7f6f8", "#117a8b"
    elif psycho_score >= 50:
        interpretation = "Moderately Suitable"
        bg_color, text_color = "#fff8e1", "#b8860b"
    elif psycho_score >= 30:
        interpretation = "Low Suitability"
        bg_color, text_color = "#fff3e6", "#cc7000"
    else:
        interpretation = "Not Suitable"
        bg_color, text_color = "#fdecea", "#b02a37"

    return render_template(
        "report_template.html",
        name=data["name"],
        email=data["email"],
        dept=data["department"],
        post=data["post"],
        resume_score=data["semantic_score"],
        tech_score=data["interview_score"],
        psycho_score=psycho_score,
        final_score=data["final_score"],
        interpretation=interpretation,
        bg_color=bg_color,
        text_color=text_color,
        tech_time=fmt_time(data["tech_time"]),
        psycho_time=fmt_time(data["psycho_time"])
    )


# ─────────────────────────────────────────────
# ADMIN ROUTES
# ─────────────────────────────────────────────
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin_user = os.getenv("ADMIN_USERNAME", "admin")
        admin_pass = os.getenv("ADMIN_PASSWORD", "admin123")

        if username == admin_user and password == admin_pass:
            session["admin_logged_in"] = True
            logger.info(f"[Admin] Login successful for user: {username}")
            return redirect(url_for("admin_dashboard"))

        logger.warning(f"[Admin] Failed login attempt for user: {username}")
        flash("Invalid username or password.", "error")

    return render_template("admin_login.html")


@app.route("/admin")
def admin_dashboard():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    try:
        with get_db() as (conn, cursor):
            # ── Candidates list ──
            cursor.execute("""
            SELECT id, name, email, department, post, resume_path,
                   semantic_score, interview_score, psychometric_score,
                   final_score, status
            FROM candidates
            ORDER BY COALESCE(final_score, semantic_score, 0) DESC
            """)
            candidates_raw = cursor.fetchall()

            # ── Analytics ──
            cursor.execute("SELECT COUNT(*) as cnt FROM candidates WHERE interview_score IS NOT NULL")
            attended = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM candidates WHERE final_score >= 50")
            selected = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM candidates WHERE final_score < 50 AND final_score IS NOT NULL")
            rejected = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM candidates")
            total_candidates = cursor.fetchone()["cnt"]

            # ── Update analytics history ──
            today_str = datetime.now().strftime("%Y-%m-%d")
            cursor.execute("SELECT COUNT(*) as cnt FROM analytics_history WHERE date=?", (today_str,))
            exists = cursor.fetchone()["cnt"] > 0

            if exists:
                cursor.execute("""
                UPDATE analytics_history SET attended=?, selected=?, rejected=? WHERE date=?
                """, (attended, selected, rejected, today_str))
            else:
                cursor.execute("""
                INSERT INTO analytics_history (date, attended, selected, rejected) VALUES (?, ?, ?, ?)
                """, (today_str, attended, selected, rejected))

            # ── Calendar data ──
            selected_month = request.args.get("month", type=int) or datetime.now().month
            selected_year = request.args.get("year", type=int) or datetime.now().year

            cursor.execute("""
            SELECT date, attended, selected, rejected
            FROM analytics_history ORDER BY date ASC
            """)
            history_rows = cursor.fetchall()

    except Exception as e:
        logger.error(f"[AdminDashboard] DB error: {e}")
        flash("Error loading dashboard data.", "error")
        return render_template("admin.html", candidates=[], total=0,
                               attended=0, selected=0, rejected=0,
                               monthly_calendar=[], selected_month=1,
                               selected_year=2024, selected_day=None,
                               selected_day_data=None)

    # ── Build calendar ──
    month_matrix = calendar.monthcalendar(selected_year, selected_month)
    history_dict = {r["date"]: r for r in history_rows}
    monthly_calendar = []

    for week in month_matrix:
        week_data = []
        for day in week:
            if day == 0:
                week_data.append(None)
            else:
                day_str = f"{selected_year}-{selected_month:02d}-{day:02d}"
                match = history_dict.get(day_str)
                week_data.append({
                    "day": day,
                    "attended": match["attended"] if match else 0,
                    "selected": match["selected"] if match else 0,
                    "rejected": match["rejected"] if match else 0,
                })
        monthly_calendar.append(week_data)

    # ── Format candidates ──
    candidate_list = [
        {
            "id": c["id"],
            "name": c["name"],
            "email": c["email"],
            "department": c["department"],
            "post": c["post"],
            "resume": c["resume_path"],
            "semantic": c["semantic_score"],
            "interview": c["interview_score"],
            "psychometric": c["psychometric_score"],
            "final": c["final_score"],
            "status": c["status"],
        }
        for c in candidates_raw
    ]

    selected_day = request.args.get("day", type=int)
    selected_day_data = None
    if selected_day:
        day_str = f"{selected_year}-{selected_month:02d}-{selected_day:02d}"
        match = history_dict.get(day_str)
        if match:
            selected_day_data = {
                "attended": match["attended"],
                "selected": match["selected"],
                "rejected": match["rejected"],
            }

    return render_template(
        "admin.html",
        candidates=candidate_list,
        total=total_candidates,
        attended=attended,
        selected=selected,
        rejected=rejected,
        monthly_calendar=monthly_calendar,
        selected_month=selected_month,
        selected_year=selected_year,
        selected_day=selected_day,
        selected_day_data=selected_day_data
    )


@app.route("/admin/evaluate/<int:candidate_id>")
def admin_evaluate(candidate_id):
    """Re-evaluate a candidate using local AI (admin action)."""
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    try:
        with get_db() as (conn, cursor):
            cursor.execute("""
            SELECT name, email, post, resume_path, department
            FROM candidates WHERE id = ?
            """, (candidate_id,))
            data = cursor.fetchone()
    except Exception as e:
        logger.error(f"[AdminEvaluate] DB error: {e}")
        flash("Database error during evaluation.", "error")
        return redirect(url_for("admin_dashboard"))

    if not data:
        flash("Candidate not found.", "error")
        return redirect(url_for("admin_dashboard"))

    name = data["name"]
    email = data["email"]
    post = data["post"]
    resume_path = data["resume_path"]
    department = data["department"]

    # ── Extract resume text ──
    ok, resume_text = extract_resume_text(resume_path)
    if not ok or not resume_text.strip():
        resume_text = f"{name} {department} faculty application"
        logger.warning(f"[AdminEvaluate] Empty/failed resume text for candidate {candidate_id}")

    # ── Local AI evaluation ──
    result = evaluate_resume(resume_text, department)

    semantic = result["semantic_score"]
    research = result["research_score"]
    teaching = result["teaching_score"]
    overall_summary = result["overall_summary"]
    shortlist = result["shortlist"]

    # ── Send email notification ──
    try:
        if shortlist == "Yes":
            send_shortlist_email(name, email, post)
        else:
            send_rejection_email(name, email, post)
    except Exception as e:
        logger.warning(f"[AdminEvaluate] Email notification failed for {email}: {e}")

    # ── Update database ──
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with get_db() as (conn, cursor):
            cursor.execute("""
            UPDATE candidates
            SET semantic_score = ?, research_score = ?, teaching_score = ?,
                overall_summary = ?, shortlist = ?, updated_at = ?, status = 'Pending'
            WHERE id = ?
            """, (semantic, research, teaching, overall_summary, shortlist, now, candidate_id))
    except Exception as e:
        logger.error(f"[AdminEvaluate] DB update failed: {e}")
        flash("Evaluation completed but failed to save. Contact support.", "error")
        return redirect(url_for("admin_dashboard"))

    return render_template(
        "results.html",
        candidate_id=candidate_id,
        semantic_score=semantic,
        research_score=research,
        teaching_score=teaching,
        research_summary=result["research_summary"],
        teaching_summary=result["teaching_summary"],
        overall_summary=overall_summary,
        shortlist=shortlist
    )


@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("home"))


@app.route("/delete/<int:candidate_id>")
def delete_candidate(candidate_id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))
    try:
        with get_db() as (conn, cursor):
            cursor.execute("DELETE FROM candidates WHERE id=?", (candidate_id,))
    except Exception as e:
        logger.error(f"[DeleteCandidate] DB error: {e}")
        flash("Failed to delete candidate.", "error")
    return redirect(url_for("admin_dashboard"))


# ─────────────────────────────────────────────
# QUESTION UPLOAD
# ─────────────────────────────────────────────
@app.route("/upload-questions", methods=["GET", "POST"])
def upload_questions():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            flash("No file selected.", "error")
            return render_template("upload_questions.html")

        filename = file.filename.lower()

        try:
            import pandas as pd
            with get_db() as (conn, cursor):
                if filename.endswith(".csv"):
                    # Psychometric questions
                    df = pd.read_csv(file)
                    cursor.execute("DELETE FROM questions WHERE type='psychometric'")
                    for _, row in df.iterrows():
                        cursor.execute("""
                        INSERT INTO questions
                        (department, subject, question, option1, option2, option3, option4, correct_option, type)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            "general", "psychometric",
                            row["question"], row["option1"], row["option2"],
                            row["option3"], row["option4"], row["answer_index"], "psychometric"
                        ))
                    flash("Psychometric questions uploaded successfully.", "success")

                elif filename.endswith(".xlsx"):
                    # Technical questions (one sheet per department)
                    xls = pd.ExcelFile(file)
                    count = 0
                    for sheet in xls.sheet_names:
                        dept = sheet.lower().strip()
                        df = pd.read_excel(xls, sheet_name=sheet)
                        df.columns = df.columns.str.strip().str.lower()
                        for _, row in df.iterrows():
                            cursor.execute("""
                            INSERT INTO questions
                            (department, subject, question, option1, option2, option3, option4, correct_option, type)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                dept, row["subject"], row["question"],
                                row["option1"], row["option2"],
                                row["option3"], row["option4"],
                                row["correct_option"], "technical"
                            ))
                            count += 1
                    flash(f"Technical questions uploaded successfully ({count} questions).", "success")

                else:
                    flash("Only .csv (psychometric) or .xlsx (technical) files are supported.", "error")

        except Exception as e:
            logger.error(f"[UploadQuestions] Error: {e}")
            flash(f"Upload failed: {str(e)}", "error")

    return render_template("upload_questions.html")


# ─────────────────────────────────────────────
# HEALTH CHECK (for Render)
# ─────────────────────────────────────────────
@app.route("/health")
def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}, 200


# ─────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
