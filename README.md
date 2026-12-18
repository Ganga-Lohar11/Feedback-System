# Workshop Feedback Software System

## Project Overview

The **Workshop Feedback Software System** is a full-stack web application built with **Python**, **FastAPI**, **SQLite**, and **Jinja2** that separates participant feedback collection from administrative analytics. Participants submit evaluations through a standalone single-page 5-question form, while administrators log into a protected dashboard to inspect overall average scores, per-question metrics, and an automated **Positive vs. Negative** sentiment bifurcation.

---

## Problem Statement

Training workshops and technical sessions often collect participant feedback using unstructured spreadsheets or manual paper forms, making it slow to evaluate session effectiveness, track topic coverage, identify whether theory and hands-on practice were balanced, and aggregate overall satisfaction scores. A lightweight, self-hosted system with clear separation between participant entry and admin analytics solves this without heavy external infrastructure.

---

## Objectives

- Provide a friction-free **Participant Module** displaying all 5 structured evaluation questions on a single page.
- Separate the **Participant Module** and **Admin Module** cleanly, exposing the participant entry option directly on the login portal while keeping admin analytics restricted behind authentication.
- Implement secure **Admin Login**, **Home**, **Feedback Analysis**, and **Logout** workflows.
- Automatically compute each submission's normalized score (1.00–5.00), classify responses into **Positive** (`>= 3.50`) and **Negative** (`< 3.50`), and calculate the overall average across all submitted feedback.
- Expose clean **FastAPI REST API** endpoints backed by **SQLite** and validated by an automated **pytest** suite.

---

## Technologies Used

| Layer | Technology |
| --- | --- |
| Backend & REST API | Python 3.12+, FastAPI, Pydantic, Uvicorn |
| Database | SQLite (`sqlite3` standard library) |
| Authentication | PBKDF2-HMAC-SHA256 (`hashlib`) + signed `HttpOnly` cookies (`itsdangerous`) |
| Frontend UI | Jinja2 HTML Templates, CSS3, Vanilla JavaScript |
| Testing | pytest, httpx (`fastapi.testclient.TestClient`) |

---

## Project Folder Structure

```text
Workshop/
├── app/
│   ├── __init__.py
│   ├── auth.py                        # Signed session cookie management
│   ├── config.py                      # Environment-backed app settings
│   ├── database.py                    # SQLite schema initialization & queries
│   ├── main.py                        # FastAPI REST API & Jinja2 page routes
│   ├── schemas.py                     # Pydantic models & question option enums
│   ├── services.py                    # Password hashing, scoring & analytics
│   ├── static/
│   │   ├── css/
│   │   │   └── styles.css             # Responsive UI styles
│   │   └── js/
│   │       └── app.js                 # Async form submission & password toggle
│   └── templates/
│       ├── base.html                  # Shared navigation layout
│       ├── admin_login.html           # Portal: Admin Login + Participant Module entry
│       ├── admin_dashboard.html       # Admin Home & Feedback Analysis dashboard
│       └── participant_feedback.html  # Single-page 5-question participant form
├── tests/
│   ├── __init__.py
│   └── test_feedback_system.py        # End-to-end REST & UI automated tests
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Installation Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/Ganga-Lohar11/Feedback-System.git
   cd Feedback-System
   ```

2. **Create and activate a virtual environment** *(recommended)*
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

---

## How to Run the Project

Start the FastAPI server with Uvicorn:

```bash
uvicorn app.main:app --reload
```

Open your browser:

- **Login & Module Portal:** `http://127.0.0.1:8000/` (or `http://127.0.0.1:8000/admin/login`)
- **Participant Feedback Form:** `http://127.0.0.1:8000/feedback`
- **Interactive API Docs (Swagger UI):** `http://127.0.0.1:8000/docs`

### Default Admin Credentials

- **Username:** `admin`
- **Password:** `admin123`

*(Override defaults using `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `FEEDBACK_SECRET_KEY`, and `FEEDBACK_DB_PATH` environment variables.)*

### Run Automated Tests

```bash
pytest -v
```

---

## Features & Expected Output

### 1. Login Portal (`/`, `/login`, `/admin/login`)
- Displays **Admin Login** alongside a dedicated **Participant Module** card (`Open Participant Feedback Form` -> `/feedback`) so participants can access feedback without admin credentials.

### 2. Participant Module (`/feedback`)
Single-page form presenting all 5 required questions:
1. *Whether the topics are covered as per the plan?* (`a. Not covered`, `b. Covered`)
2. *Understanding or knowledge of the resource person (rate):* (`1 - Poor` to `5 - Excellent`)
3. *The topics covered in both theory and hands-on helpfully?* (5-point Likert scale)
4. *The topics are supportive for examination?* (5-point Likert scale)
5. *We need specific training on a particular topic further.* (`No`, `Maybe`, `Yes` + optional topic name)

### 3. Admin Module (`/admin/dashboard`)
- Navigation contains **Home**, **Feedback Analysis**, and **Logout**.
- **Feedback Analysis** displays:
  - Total response count
  - **Overall average score** across all feedback given (e.g., `3.50 / 5.00`)
  - **Positive vs. Negative bifurcation** (counts, percentage split bar, and filterable table)
  - Question-by-question averages and requested follow-up training topics

### 4. REST API Endpoints
- `GET /api/health` — Returns `{"status": "ok"}`
- `POST /api/feedback` — Validates and persists participant feedback (`201 Created`)
- `POST /api/admin/login` — Authenticates admin and sets signed `HttpOnly` session cookie
- `POST /api/admin/logout` — Clears admin session cookie
- `GET /api/admin/analysis` — Protected summary with positive/negative bifurcation and overall/per-question averages (supports `?sentiment=positive|negative`)
- `GET /api/admin/feedback` — Protected list of feedback submissions

### Expected Test Output

```text
tests/test_feedback_system.py::test_health_endpoint PASSED
tests/test_feedback_system.py::test_login_page_exposes_participant_module_option PASSED
tests/test_feedback_system.py::test_participant_single_page_renders_all_five_questions PASSED
tests/test_feedback_system.py::test_participant_feedback_submission_and_validation PASSED
tests/test_feedback_system.py::test_participant_html_form_post_fallback PASSED
tests/test_feedback_system.py::test_admin_auth_protection_and_login_logout PASSED
tests/test_feedback_system.py::test_admin_analysis_bifurcation_and_averages PASSED
7 passed
```
