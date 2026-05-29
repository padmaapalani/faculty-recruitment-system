# Faculty AI Recruitment System

AI-powered faculty recruitment platform built with Flask, local NLP evaluation (no API keys required), and SQLite — fully deployment-ready for Render.

---

## Table of Contents

1. [What Was Fixed](#what-was-fixed)
2. [Project Structure](#project-structure)
3. [Local Setup](#local-setup)
4. [Environment Variables](#environment-variables)
5. [Email Configuration](#email-configuration)
6. [Render Deployment Guide](#render-deployment-guide)
7. [GitHub Safe Push Guide](#github-safe-push-guide)
8. [Admin Usage](#admin-usage)
9. [How the Local AI Works](#how-the-local-ai-works)
10. [Troubleshooting](#troubleshooting)

---

## What Was Fixed

### A. Removed All External API Dependencies
- **Removed:** Google Gemini API, `google-generativeai` package, Brevo/Resend API
- **Replaced with:** Local NLP engine using TF-IDF cosine similarity + rule-based keyword scoring
- No API keys needed. Zero cost. Works offline.

### B. Fixed Flask Server Errors
- Added `try-except` blocks around every route
- Fixed missing `return` statement in `submit_test` (syntax bug)
- Added proper input validation on all form submissions
- Fixed `result` variable referenced before assignment in `admin_evaluate`
- Replaced bare string error returns with `flash()` messages
- Added `413` handler for oversized file uploads

### C. Fixed Email Automation
- Replaced Brevo HTTP API (broken on Render) with standard SMTP via `smtplib`
- Email credentials loaded from environment variables only
- Email failure no longer crashes the server — falls back to logging
- Works with Gmail App Passwords, Outlook, or any SMTP provider

### D. Security Fixes
- Removed all hardcoded API keys and secrets
- All secrets now in `.env` (excluded from git via `.gitignore`)
- Added `.env.example` template (safe to commit)
- Secure file uploads: magic byte validation, path traversal prevention, size limits
- Flask `secret_key` loaded from environment variable
- Admin credentials configurable via environment variables
- `SESSION_COOKIE_HTTPONLY = True` and `SESSION_COOKIE_SAMESITE = "Lax"`

### E. Render Deployment
- Replaced `python app.py` Procfile with proper `gunicorn` command
- Added `render.yaml`, `runtime.txt`
- Added `/health` endpoint for Render health checks
- `debug=False` enforced in production via env var
- SQLite WAL mode enabled for better concurrency

### F. Project Cleanup
- Modular structure: `services/`, `utils/`
- `services/ai_engine.py` — local AI evaluation
- `services/email_service.py` — SMTP email
- `utils/db.py` — database context manager, migrations
- `utils/file_utils.py` — secure file upload
- Removed duplicate code, dead imports, unused variables
- Added logging throughout

### G. Database Fixes
- Added `analytics_history` table creation (was missing — caused dashboard crashes)
- Added auto-migration for missing columns (upgrades old databases)
- Used `sqlite3.Row` for column-name-based access
- WAL journal mode for better concurrent access on Render

---

## Project Structure

```
faculty_recruitment_fixed/
├── app.py                    ← Main Flask application
├── requirements.txt          ← Python dependencies
├── Procfile                  ← Gunicorn start command (Render)
├── render.yaml               ← Render deployment config
├── runtime.txt               ← Python version for Render
├── .env.example              ← Environment variable template (safe to commit)
├── .env                      ← Your actual secrets (NEVER commit this)
├── .gitignore                ← Excludes .env, *.db, venv, resumes
│
├── services/
│   ├── __init__.py
│   ├── ai_engine.py          ← Local NLP evaluation (replaces Gemini)
│   └── email_service.py      ← SMTP email service
│
├── utils/
│   ├── __init__.py
│   ├── db.py                 ← DB connection manager, init, migrations
│   └── file_utils.py         ← Secure PDF upload and text extraction
│
├── templates/                ← All original HTML templates (unchanged)
│   ├── index.html
│   ├── openings.html
│   ├── apply.html
│   ├── base.html
│   ├── admin.html
│   ├── admin_login.html
│   ├── candidate_login.html
│   ├── psychometric.html
│   ├── report_template.html
│   ├── results.html
│   ├── select_subject.html
│   ├── test_page.html
│   ├── test_result.html
│   └── upload_questions.html
│
└── static/
    └── resumes/
        └── .gitkeep          ← Keeps the folder in git (PDFs excluded)
```

---

## Local Setup

### Prerequisites
- Python 3.11+
- pip

### Step 1: Clone/copy the project
```bash
cd your-projects-folder
# If cloning from GitHub:
git clone https://github.com/your-username/faculty-recruitment.git
cd faculty-recruitment
```

### Step 2: Create a virtual environment
```bash
python -m venv venv

# Activate:
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### Step 3: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Set up environment variables
```bash
cp .env.example .env
```
Now edit `.env` and fill in your values (see [Environment Variables](#environment-variables)).

### Step 5: Run the application
```bash
python app.py
```
Open: http://localhost:5000

### Step 6: Access admin panel
- URL: http://localhost:5000/admin-login
- Default username: `admin`
- Default password: `admin123`
- **Change these in `.env` before deploying!**

---

## Environment Variables

| Variable | Description | Example |
|---|---|---|
| `SECRET_KEY` | Flask session secret | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `FLASK_DEBUG` | Enable debug mode | `false` (always in production) |
| `ADMIN_USERNAME` | Admin login username | `admin` |
| `ADMIN_PASSWORD` | Admin login password | `StrongP@ssword123` |
| `DATABASE_PATH` | SQLite file path | `recruitment.db` or `/data/recruitment.db` |
| `MAIL_SERVER` | SMTP server hostname | `smtp.gmail.com` |
| `MAIL_PORT` | SMTP port | `587` |
| `MAIL_USERNAME` | Sender email address | `yourname@gmail.com` |
| `MAIL_PASSWORD` | Email password/app password | `abcd efgh ijkl mnop` |
| `MAIL_SENDER` | Display name for emails | `Faculty Recruitment` |

**To generate a secure SECRET_KEY:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Email Configuration

### Gmail (Recommended)
1. Enable 2-Factor Authentication on your Google account
2. Go to: https://myaccount.google.com/apppasswords
3. Create an App Password for "Mail"
4. Use the 16-character password as `MAIL_PASSWORD`

```
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=yourname@gmail.com
MAIL_PASSWORD=abcd efgh ijkl mnop
```

### Outlook / Office 365
```
MAIL_SERVER=smtp.office365.com
MAIL_PORT=587
MAIL_USERNAME=yourname@outlook.com
MAIL_PASSWORD=your-password
```

### Brevo (free tier, 300 emails/day)
1. Go to: https://app.brevo.com → SMTP & API → SMTP tab
2. Copy the SMTP key (not the API key)
```
MAIL_SERVER=smtp-relay.brevo.com
MAIL_PORT=587
MAIL_USERNAME=your-brevo-login-email
MAIL_PASSWORD=your-brevo-smtp-key
```

**If email is not configured:** The system will continue to work normally. Email details are logged to the server console instead of being sent. No server crashes.

---

## Render Deployment Guide

### Step 1: Push code to GitHub (see safety guide below first)

### Step 2: Create a new Web Service on Render
1. Go to https://render.com → New → Web Service
2. Connect your GitHub repository
3. Configure:
   - **Name:** `faculty-ai-recruitment`
   - **Environment:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --workers 2 --timeout 120 --bind 0.0.0.0:$PORT`

### Step 3: Set Environment Variables in Render
Go to: Dashboard → Your Service → Environment → Add Environment Variable

Set **all** variables from the table above. Render auto-injects `PORT` — do not set it manually.

Critical variables to set:
```
SECRET_KEY        → click "Generate" button in Render
ADMIN_USERNAME    → admin (or your choice)
ADMIN_PASSWORD    → a strong password
MAIL_USERNAME     → your email (if using email)
MAIL_PASSWORD     → your app password
FLASK_DEBUG       → false
```

### Step 4: Deploy
Click "Create Web Service". Render will:
1. Install dependencies from `requirements.txt`
2. Start gunicorn
3. Ping `/health` to verify it's running

### Step 5: SQLite Persistence on Render (Important!)
Render's free tier has **ephemeral storage** — the SQLite database is lost on redeploy.

**Free tier workaround:** Use the existing database from your local machine:
- Download `recruitment.db` from your service shell occasionally
- Accept that free tier data resets on deploy

**Paid tier solution ($7/month):**
1. In `render.yaml`, uncomment the `disk:` section
2. Set `DATABASE_PATH=/data/recruitment.db` in environment variables
3. Redeploy — data will now persist

---

## GitHub Safe Push Guide

### Step 1: Remove exposed secrets from git history
Your `.env` file with API keys was previously committed. Run these commands:

```bash
# Install git-filter-repo (safer than filter-branch)
pip install git-filter-repo

# Remove .env from ALL git history
git filter-repo --path .env --invert-paths --force

# Remove the old database (contains candidate data)
git filter-repo --path recruitment.db --invert-paths --force

# Remove venv (large, unnecessary in git)
git filter-repo --path venv --invert-paths --force
```

### Step 2: Verify .gitignore is working
```bash
git status
# .env, *.db, venv/ should NOT appear in the list
```

### Step 3: Add all new files and push
```bash
git add .
git commit -m "Refactor: remove API keys, add local AI, fix deployment"
git push origin main --force   # --force needed after history rewrite
```

### Step 4: Revoke old API keys immediately
- Google Gemini: https://aistudio.google.com/app/apikey → Delete the exposed keys
- Brevo: https://app.brevo.com → Settings → API Keys → Delete old key

---

## Admin Usage

### Evaluating Candidates
1. Login at `/admin-login`
2. Dashboard shows all candidates sorted by score
3. Click **"Evaluate"** next to a candidate to run local AI evaluation
4. Evaluation sends email notification (if configured)

### Uploading Questions
Go to `/upload-questions` (must be logged in as admin)

**Technical Questions (.xlsx format):**
- One sheet per department (sheet name = department code: `cse`, `it`, `ece`, etc.)
- Required columns: `subject`, `question`, `option1`, `option2`, `option3`, `option4`, `correct_option`
- `correct_option`: integer 1-4

**Psychometric Questions (.csv format):**
- Required columns: `question`, `option1`, `option2`, `option3`, `option4`, `answer_index`
- `answer_index`: integer 1-4

### Candidate Workflow
1. Candidate visits `/openings`
2. Selects department → `/apply/{dept}`
3. Fills form + uploads PDF resume → submitted to `/evaluate`
4. Receives confirmation
5. Admin evaluates → score computed
6. Candidate logs in at `/candidate-login` using their name + email
7. Takes technical test → psychometric test
8. Final score computed; admin sees results in dashboard

---

## How the Local AI Works

The `services/ai_engine.py` module replaces Gemini with three layers:

### Layer 1: TF-IDF Cosine Similarity
Computes semantic similarity between the resume text and department keywords using TF-IDF vectors. No pre-trained model needed — pure math.

### Layer 2: Keyword Matching
Counts how many domain-specific, research, and teaching keywords appear in the resume. Each keyword list is tuned per department (IT, CSE, Civil, Mech, ECE, EEE, AIDS, Maths, Physics, Chemistry).

### Layer 3: Rule-Based Scoring
Pattern matching for:
- **Research indicators:** "scopus", "ieee", "publications", "phd", number of publications
- **Teaching indicators:** "professor", "lecturer", "years of teaching", curriculum design
- **Degree detection:** PhD = +15 bonus, M.Tech = +5, etc.

### Score Composition
```
research_score = 50% rule-based + 40% keyword match + 10% degree bonus
teaching_score = 60% rule-based + 40% keyword match
semantic_score = 40% TF-IDF + 30% domain keywords + 20% teaching + 10% research
final_score    = 40% semantic + 40% technical test + 20% psychometric
```

### Shortlisting
A candidate is shortlisted if:
- `semantic_score >= 35`, OR
- `research_score >= 50 AND teaching_score >= 45`

---

## Troubleshooting

### "500 Internal Server Error" on form submission
- Check Render logs: Dashboard → Logs
- Most common cause: `static/resumes/` folder doesn't exist
- Fix: the app creates it automatically, but verify write permissions

### Email not sending
- Check server logs for `[Email]` prefixed messages
- Email failures are logged but don't break the app
- Verify `MAIL_USERNAME` and `MAIL_PASSWORD` are set in Render environment
- For Gmail: use an App Password, not your account password

### Database resets on each Render deploy (free tier)
- This is expected on Render free tier (ephemeral filesystem)
- Upgrade to Render Starter plan ($7/month) and enable persistent disk
- Set `DATABASE_PATH=/data/recruitment.db`

### "Candidate not found" on candidate login
- Name must match exactly (case-sensitive) as entered during application
- Email must match exactly

### `analytics_history` table error
- Run the app once locally — `init_db()` will create the table
- Or deploy — it's created on startup

### Questions table missing `type` column
- `init_db()` auto-migrates this on startup

### Gunicorn workers crashing
- Increase timeout in Procfile: `--timeout 180`
- Reduce workers to 1 if memory is limited on free tier

---

## Tech Stack

| Layer | Technology |
|---|---|
| Web framework | Flask 3.0 |
| WSGI server | Gunicorn |
| Database | SQLite (WAL mode) |
| PDF extraction | pypdf |
| AI/NLP | TF-IDF + cosine similarity + rule-based (local) |
| Email | Python smtplib (SMTP/TLS) |
| Data processing | pandas + openpyxl |
| Deployment | Render |
| Language | Python 3.11 |
