# Workshop Feedback Software System

A two-module web application built with **Python**, **FastAPI (REST API)**, **SQLite**, and **Jinja2** templates.

## Modules

1. **Login & Portal Page** (`/`, `/login`, `/admin/login`)
   - Displays **Admin Login** alongside a dedicated **Participant Module** entry option (`/feedback`).

2. **Participant Module** (`/feedback`)
   - Separate single-page feedback form containing all 5 evaluation questions:
     1. Whether the topics are covered as per the plan? (`a. Not covered`, `b. Covered`)
     2. Understanding or knowledge of the resource person (1–5 rating)
     3. Topics covered in both theory and hands-on helpfully? (1–5 scale)
     4. Topics are supportive for examination? (1–5 scale)
     5. Need specific training on a particular topic further (`No`, `Maybe`, `Yes` + optional topic name)

3. **Admin Module** (`/admin/dashboard`)
   - Protected by PBKDF2-HMAC-SHA256 password hashing in SQLite and signed `HttpOnly` session cookies.
   - Dashboard navigation strictly separated into **Home**, **Feedback Analysis**, and **Logout**.
   - **Feedback Analysis**:
     - Bifurcates all feedback into **Positive** (`score >= 3.50`) and **Negative** (`score < 3.50`) with counts, percentages, and filterable table.
     - Computes the **overall average score** of all feedback given, plus per-question averages and further-training topic demand.

## Default Admin Credentials

- **Username:** `admin`
- **Password:** `admin123`

*(Override via `ADMIN_USERNAME` and `ADMIN_PASSWORD` environment variables.)*

## Running Locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- Login & Module Entry: `http://127.0.0.1:8000/` (or `http://127.0.0.1:8000/admin/login`)
- Participant Feedback Form: `http://127.0.0.1:8000/feedback`
- Interactive API Docs (Swagger): `http://127.0.0.1:8000/docs`

## Running Tests

```bash
pytest -v
```
