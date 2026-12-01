# ResumeCraft AI – AI-Powered Resume Builder (Django)

A full-stack, SaaS-style AI-powered Resume Builder built with **Python, Django, PostgreSQL (Neon) / SQLite, Bootstrap 5, Google Gemini SDK, and xhtml2pdf**. Designed to look and function like a commercial product while keeping the Django architecture clean, modular, and easy to deploy on Render.

---

## Features
- **Modern SaaS UI**: Navy Blue, White & Purple aesthetic with responsive Bootstrap 5 layouts, Font Awesome 6 icons, and interactive mockup landing page.
- **Complete Django Authentication**: Registration (`Full Name`, `Email`, `Username`, `Password`, `Confirm Password`), username/email login with Remember Me, logout, account profile updates, and PBKDF2 password hashing.
- **User Dashboard**: Multi-resume management with completion score, last-updated timestamps, Edit / Preview / PDF Download / Delete actions, empty state, and 1-click Sample Resume generator.
- **10-Step Resume Creation Wizard**:
  1. Personal Information (+ optional Profile Picture upload with Pillow validation)
  2. Professional Summary & Career Objective (with Gemini AI Writer)
  3. Education (Dynamic Django inline formsets: add/edit/delete)
  4. Work Experience (Dynamic formsets + "Currently Working" toggle + AI bullet improver)
  5. Projects (Dynamic formsets + AI bullet improver)
  6. Categorized Skills (`Programming Languages`, `Frameworks`, `Databases`, `Tools`, `Soft Skills`, `Other Skills` + AI role suggestions)
  7. Certifications & Credentials
  8. Additional Information (`Languages`, `Interests`, `Volunteer Experience`, `Awards`, `Publications` — optional/skippable)
  9. Template Selection
  10. Final Preview + ATS Analyzer + Job Description Matcher + A4 PDF Download
- **4 Distinct Resume Templates**:
  - **Modern Professional** (`modern.html`): ATS-friendly single-column layout with navy blue headings.
  - **Classic Corporate** (`classic.html`): Formal black-and-white serif executive resume.
  - **Creative Modern** (`creative.html`): Two-column layout with dark sidebar for skills & contact links.
  - **Tech Developer** (`developer.html`): Developer-focused layout featuring monospace accents, tech stack pills, and prominent GitHub/Live project links.
- **6 Google Gemini AI Features (`google-genai` SDK)**:
  - Summary Generator, Project Improver, Experience Enhancer, Skill Suggestions, ATS Resume Analyzer, and Job Description Matcher—always displayed separately with Accept/Edit/Reject controls and strict anti-hallucination instructions.
- **A4 PDF Export**: Converts the exact selected template HTML directly to downloadable `<Candidate_Name>_Resume.pdf`.

---

## Technologies Used
- **Backend**: Python 3.10+, Django 5.x / 6.x, Django ORM, Django Auth
- **Database**: Neon PostgreSQL (`psycopg2-binary`, `dj-database-url`) in production; SQLite locally
- **AI**: Google Gemini API via official `google-genai` SDK
- **PDF Generation**: `xhtml2pdf` (A4 HTML-to-PDF rendering with Pillow image support)
- **Frontend**: HTML5, CSS3, Bootstrap 5.3, Vanilla JavaScript, Font Awesome 6
- **Deployment**: WhiteNoise, Gunicorn, Render (`build.sh`, `render.yaml`, `Procfile`)

---

## Project Structure

```text
resumecraft/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── Procfile
├── build.sh
├── render.yaml
├── README.md
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── accounts/
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
├── resumes/
│   ├── migrations/
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── services.py
│   ├── urls.py
│   ├── views.py
│   └── tests.py
├── ai_assistant/
│   ├── services.py
│   ├── urls.py
│   ├── views.py
│   └── tests.py
├── templates/
│   ├── base.html
│   ├── landing.html
│   ├── dashboard.html
│   ├── authentication/
│   ├── resumes/
│   └── resume_templates/
│       ├── modern.html
│       ├── classic.html
│       ├── creative.html
│       └── developer.html
├── static/
│   ├── css/main.css
│   ├── js/main.js
│   └── images/logo.svg
└── media/
```

---

## Local Setup & Installation (Windows PowerShell)

### 1. Create & Activate Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:
```powershell
copy .env.example .env
```
Edit `.env` and add your Google Gemini API key (free at [Google AI Studio](https://aistudio.google.com/apikey)):
```env
SECRET_KEY=your-local-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
# Leave DATABASE_URL commented out locally to use SQLite automatically
```

### 4. Apply Database Migrations
```powershell
python manage.py migrate
```
*(This automatically creates all tables and seeds the 4 templates into `ResumeTemplate`.)*

### 5. Create Superuser (for Django Admin)
```powershell
python manage.py createsuperuser
```

### 6. Run Automated Tests
```powershell
python manage.py test -v 2
```

### 7. Start Development Server
```powershell
python manage.py runserver
```
Open `http://127.0.0.1:8000/` in your browser.

---

## PDF Generation Requirements
- Uses pure-Python `xhtml2pdf` + `reportlab` + `Pillow` (no external GTK/Cairo binary installers required on Windows).
- Every resume template uses `@page { size: A4; }` and `page-break-inside: avoid` rules so multi-page PDFs preserve margins, colors, and section integrity.

---

## Deployment on Render + Neon PostgreSQL

1. Create a free PostgreSQL database on **Neon** (`https://neon.tech`) and copy the PostgreSQL connection string (`postgresql://...?sslmode=require`).
2. Push this repository to **GitHub**.
3. On **Render** (`https://render.com`), create a new **Web Service** linked to your GitHub repo (or use the `render.yaml` Blueprint):
   - **Build Command**: `./build.sh`
   - **Start Command**: `python manage.py migrate --no-input && gunicorn config.wsgi:application`
4. Configure Environment Variables on Render:
   - `SECRET_KEY`: Random 50-character secret string
   - `DEBUG`: `False`
   - `ALLOWED_HOSTS`: `*`
   - `DATABASE_URL`: Your Neon PostgreSQL connection string
   - `GEMINI_API_KEY`: Your Google Gemini API key
   - `GEMINI_MODEL`: `gemini-2.5-flash`

### Free-Tier Limitations Note
- Render free-tier web instances spin down after ~15 minutes of inactivity (first wake-up request takes ~30–50 seconds).
- Render's ephemeral local filesystem resets uploaded `media/` profile pictures on redeploy/restart; for persistent uploaded profile photos in production, configure cloud object storage (such as S3 or Cloudinary).
- Google Gemini free-tier API keys are subject to per-minute and daily request quotas.
