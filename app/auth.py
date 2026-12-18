"""Signed cookie session management for Admin authentication."""

from __future__ import annotations

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from starlette.requests import Request
from starlette.responses import Response

SESSION_COOKIE_NAME = "feedback_admin_session"


class SessionManager:
    """Create and validate signed session tokens for logged-in admins."""

    def __init__(self, secret_key: str, max_age_seconds: int = 60 * 60 * 8) -> None:
        self.serializer = URLSafeTimedSerializer(secret_key, salt="admin-session")
        self.max_age_seconds = max_age_seconds

    def create_token(self, username: str) -> str:
        """Sign a session token containing the authenticated username."""
        return self.serializer.dumps({"username": username})

    def verify_token(self, token: str | None) -> str | None:
        """Return the username if token is valid and unexpired, else None."""
        if not token:
            return None
        try:
            data = self.serializer.loads(token, max_age=self.max_age_seconds)
        except (BadSignature, SignatureExpired):
            return None
        username = data.get("username") if isinstance(data, dict) else None
        return str(username) if username else None

    def set_session_cookie(self, response: Response, username: str) -> None:
        """Attach an HttpOnly signed session cookie to the response."""
        token = self.create_token(username)
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=token,
            max_age=self.max_age_seconds,
            httponly=True,
            samesite="lax",
            path="/",
        )

    def clear_session_cookie(self, response: Response) -> None:
        """Expire the admin session cookie."""
        response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")

    def get_authenticated_admin(self, request: Request) -> str | None:
        """Extract and validate the admin username from the request cookie."""
        token = request.cookies.get(SESSION_COOKIE_NAME)
        return self.verify_token(token)
