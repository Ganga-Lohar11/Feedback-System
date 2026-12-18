"""FastAPI application entry point with REST API and Jinja2 UI routes."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.auth import SessionManager
from app.config import Settings, get_settings
from app.database import Database
from app.schemas import (
    FURTHER_TRAINING_LABELS,
    LIKERT_LABELS,
    RESOURCE_RATING_LABELS,
    TOPICS_COVERED_LABELS,
    AdminLoginRequest,
    FeedbackAnalysisSummary,
    FeedbackCreate,
    FeedbackRecord,
)
from app.services import analyze_feedback, verify_password

APP_DIR = Path(__file__).resolve().parent


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    runtime_settings = settings or get_settings()
    db = Database(runtime_settings.db_path)
    db.init_schema(runtime_settings)
    session_manager = SessionManager(
        secret_key=runtime_settings.secret_key,
        max_age_seconds=runtime_settings.session_max_age_seconds,
    )

    app = FastAPI(
        title="Workshop Feedback Software System",
        version="1.0.0",
        description="Participant feedback collection and Admin sentiment/average analysis system.",
    )
    app.state.settings = runtime_settings
    app.state.db = db
    app.state.session_manager = session_manager

    app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")
    templates = Jinja2Templates(directory=str(APP_DIR / "templates"))

    def require_admin_api(request: Request) -> str:
        """Dependency for protected Admin REST API routes."""
        username = session_manager.get_authenticated_admin(request)
        if not username:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Admin authentication required.",
            )
        return username

    def authenticate_admin(username: str, password: str) -> str | None:
        """Validate admin credentials against SQLite."""
        admin = db.get_admin_by_username(username.strip())
        if not admin or not verify_password(password, admin["password_hash"]):
            return None
        return admin["username"]

    def participant_context(
        request: Request,
        submitted: FeedbackRecord | None = None,
        error: str | None = None,
    ) -> dict:
        """Shared template context for the single-page participant feedback form."""
        return {
            "request": request,
            "is_admin": bool(session_manager.get_authenticated_admin(request)),
            "topics_covered_options": TOPICS_COVERED_LABELS,
            "resource_rating_options": RESOURCE_RATING_LABELS,
            "likert_options": LIKERT_LABELS,
            "further_training_options": FURTHER_TRAINING_LABELS,
            "submitted": submitted,
            "error": error,
        }

    # ------------------------------------------------------------------
    # HTML UI Routes — Participant Module
    # ------------------------------------------------------------------

    @app.get("/feedback", response_class=HTMLResponse)
    def participant_feedback_page(request: Request) -> HTMLResponse:
        """Render the single-page 5-question participant feedback form."""
        return templates.TemplateResponse(
            request=request,
            name="participant_feedback.html",
            context=participant_context(request),
        )

    @app.post("/feedback", response_class=HTMLResponse)
    def participant_feedback_form_submit(
        request: Request,
        participant_name: Optional[str] = Form(default="Anonymous"),
        topics_covered: str = Form(...),
        resource_person_rating: int = Form(...),
        theory_and_hands_on: int = Form(...),
        exam_supportive: int = Form(...),
        further_training_needed: str = Form(...),
        further_training_topic: Optional[str] = Form(default=""),
        comments: Optional[str] = Form(default=""),
    ) -> HTMLResponse:
        """Handle standard HTML form submission for participant feedback."""
        try:
            payload = FeedbackCreate(
                participant_name=participant_name,
                topics_covered=topics_covered,
                resource_person_rating=resource_person_rating,
                theory_and_hands_on=theory_and_hands_on,
                exam_supportive=exam_supportive,
                further_training_needed=further_training_needed,
                further_training_topic=further_training_topic,
                comments=comments,
            )
        except ValidationError as exc:
            return templates.TemplateResponse(
                request=request,
                name="participant_feedback.html",
                context=participant_context(request, error=str(exc)),
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        record = db.insert_feedback(payload)
        return templates.TemplateResponse(
            request=request,
            name="participant_feedback.html",
            context=participant_context(request, submitted=record),
            status_code=status.HTTP_201_CREATED,
        )

    # ------------------------------------------------------------------
    # HTML UI Routes — Admin Module
    # ------------------------------------------------------------------

    @app.get("/", response_class=HTMLResponse)
    @app.get("/admin/login", response_class=HTMLResponse)
    @app.get("/login", response_class=HTMLResponse)
    def admin_login_page(request: Request):
        """Render the Admin Login page or redirect if already authenticated."""
        if session_manager.get_authenticated_admin(request):
            return RedirectResponse(url="/admin/dashboard", status_code=status.HTTP_303_SEE_OTHER)
        return templates.TemplateResponse(
            request=request,
            name="admin_login.html",
            context={
                "request": request,
                "error": None,
                "username": "",
                "is_admin": False,
            },
        )

    @app.post("/admin/login", response_class=HTMLResponse)
    def admin_login_submit(
        request: Request,
        username: str = Form(...),
        password: str = Form(...),
    ):
        """Authenticate admin via HTML form and redirect to dashboard."""
        authenticated_user = authenticate_admin(username, password)
        if not authenticated_user:
            return templates.TemplateResponse(
                request=request,
                name="admin_login.html",
                context={
                    "request": request,
                    "error": "Invalid username or password.",
                    "username": username,
                    "is_admin": False,
                },
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        response = RedirectResponse(url="/admin/dashboard", status_code=status.HTTP_303_SEE_OTHER)
        session_manager.set_session_cookie(response, authenticated_user)
        return response

    @app.get("/admin/dashboard", response_class=HTMLResponse)
    def admin_dashboard_page(
        request: Request,
        sentiment: Optional[str] = Query(default=None),
        tab: str = Query(default="analysis"),
    ):
        """Render Admin Dashboard with Home, Feedback Analysis, and Logout."""
        admin_username = session_manager.get_authenticated_admin(request)
        if not admin_username:
            return RedirectResponse(url="/admin/login", status_code=status.HTTP_303_SEE_OTHER)

        records = db.list_feedback()
        normalized_filter = sentiment if sentiment in ("positive", "negative") else None
        analysis = analyze_feedback(records, sentiment_filter=normalized_filter)

        return templates.TemplateResponse(
            request=request,
            name="admin_dashboard.html",
            context={
                "request": request,
                "admin_username": admin_username,
                "is_admin": True,
                "active_tab": tab if tab in ("home", "analysis") else "analysis",
                "sentiment_filter": normalized_filter or "all",
                "analysis": analysis,
            },
        )

    @app.post("/admin/logout")
    def admin_logout_submit() -> RedirectResponse:
        """Clear admin session and redirect to the login page."""
        response = RedirectResponse(url="/admin/login", status_code=status.HTTP_303_SEE_OTHER)
        session_manager.clear_session_cookie(response)
        return response

    # ------------------------------------------------------------------
    # REST API Routes
    # ------------------------------------------------------------------

    @app.get("/api/health")
    def health_check() -> dict[str, str]:
        """Basic health check endpoint."""
        return {"status": "ok"}

    @app.post(
        "/api/feedback",
        response_model=FeedbackRecord,
        status_code=status.HTTP_201_CREATED,
    )
    def submit_feedback_api(payload: FeedbackCreate) -> FeedbackRecord:
        """Persist participant feedback and return scored/classified record."""
        return db.insert_feedback(payload)

    @app.post("/api/admin/login")
    def admin_login_api(payload: AdminLoginRequest) -> JSONResponse:
        """Authenticate admin via JSON REST API and issue session cookie."""
        authenticated_user = authenticate_admin(payload.username, payload.password)
        if not authenticated_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password.",
            )
        response = JSONResponse(
            content={"status": "ok", "username": authenticated_user},
            status_code=status.HTTP_200_OK,
        )
        session_manager.set_session_cookie(response, authenticated_user)
        return response

    @app.post("/api/admin/logout")
    def admin_logout_api() -> JSONResponse:
        """Clear admin session cookie via REST API."""
        response = JSONResponse(content={"status": "ok"}, status_code=status.HTTP_200_OK)
        session_manager.clear_session_cookie(response)
        return response

    @app.get("/api/admin/analysis", response_model=FeedbackAnalysisSummary)
    def get_feedback_analysis_api(
        sentiment: Optional[str] = Query(default=None),
        _admin: str = Depends(require_admin_api),
    ) -> FeedbackAnalysisSummary:
        """Return positive/negative bifurcation and average feedback scores."""
        if sentiment is not None and sentiment not in ("positive", "negative", "all"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="sentiment must be 'positive', 'negative', or 'all'.",
            )
        records = db.list_feedback()
        normalized = sentiment if sentiment in ("positive", "negative") else None
        return analyze_feedback(records, sentiment_filter=normalized)

    @app.get("/api/admin/feedback", response_model=list[FeedbackRecord])
    def list_feedback_api(
        sentiment: Optional[str] = Query(default=None),
        _admin: str = Depends(require_admin_api),
    ) -> list[FeedbackRecord]:
        """List individual feedback records (optionally filtered by sentiment)."""
        if sentiment is not None and sentiment not in ("positive", "negative", "all"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="sentiment must be 'positive', 'negative', or 'all'.",
            )
        records = db.list_feedback()
        if sentiment in ("positive", "negative"):
            return [item for item in records if item.sentiment == sentiment]
        return records

    return app


app = create_app()
