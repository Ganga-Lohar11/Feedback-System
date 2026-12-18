"""Automated test suite for the Workshop Feedback Software System."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    """Create an isolated TestClient backed by a temporary SQLite database."""
    test_settings = Settings(
        db_path=tmp_path / "test_feedback.db",
        secret_key="test-secret-key",
        default_admin_username="admin",
        default_admin_password="secret-password",
    )
    app = create_app(test_settings)
    return TestClient(app)


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_login_page_exposes_participant_module_option(client: TestClient) -> None:
    for path in ("/", "/login", "/admin/login"):
        res = client.get(path)
        assert res.status_code == 200
        assert "Admin Login" in res.text
        assert "Participant Module" in res.text
        assert 'href="/feedback"' in res.text


def test_participant_single_page_renders_all_five_questions(client: TestClient) -> None:
    res = client.get("/feedback")
    assert res.status_code == 200
    body = res.text
    assert "1. Whether the topics are covered as per the plan?" in body
    assert "a. Not covered" in body
    assert "b. Covered" in body
    assert "2. Understanding or knowledge of the resource person (rate):" in body
    assert "3. The topics covered in both theory and hands-on helpfully?" in body
    assert "4. The topics are supportive for examination?" in body
    assert "5. We need specific training on a particular topic further." in body


def test_participant_feedback_submission_and_validation(client: TestClient) -> None:
    positive_payload = {
        "participant_name": "Asha",
        "topics_covered": "covered",
        "resource_person_rating": 5,
        "theory_and_hands_on": 4,
        "exam_supportive": 5,
        "further_training_needed": "yes",
        "further_training_topic": "Async FastAPI",
        "comments": "Great hands-on examples.",
    }
    res = client.post("/api/feedback", json=positive_payload)
    assert res.status_code == 201
    data = res.json()
    assert data["participant_name"] == "Asha"
    assert data["overall_score"] == 4.75  # (5 + 5 + 4 + 5) / 4
    assert data["sentiment"] == "positive"

    # Invalid rating out of range should fail validation
    bad_payload = {**positive_payload, "resource_person_rating": 6}
    bad_res = client.post("/api/feedback", json=bad_payload)
    assert bad_res.status_code == 422


def test_participant_html_form_post_fallback(client: TestClient) -> None:
    res = client.post(
        "/feedback",
        data={
            "participant_name": "",
            "topics_covered": "not_covered",
            "resource_person_rating": "2",
            "theory_and_hands_on": "2",
            "exam_supportive": "1",
            "further_training_needed": "no",
            "further_training_topic": "",
            "comments": "Needs more lab time.",
        },
    )
    assert res.status_code == 201
    assert "Thank you!" in res.text


def test_admin_auth_protection_and_login_logout(client: TestClient) -> None:
    # Unauthenticated API requests are rejected
    assert client.get("/api/admin/analysis").status_code == 401
    assert client.get("/api/admin/feedback").status_code == 401

    # Unauthenticated HTML dashboard redirects to login
    dash_redirect = client.get("/admin/dashboard", follow_redirects=False)
    assert dash_redirect.status_code == 303
    assert dash_redirect.headers["location"] == "/admin/login"

    # Wrong password rejected
    bad_login = client.post(
        "/api/admin/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds and grants dashboard + API access
    good_login = client.post(
        "/api/admin/login",
        json={"username": "admin", "password": "secret-password"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["username"] == "admin"

    dash = client.get("/admin/dashboard")
    assert dash.status_code == 200
    assert "Feedback Analysis" in dash.text
    assert "Home" in dash.text
    assert "Logout" in dash.text
    assert 'href="/feedback"' not in dash.text

    # Logout invalidates session
    logout_res = client.post("/api/admin/logout")
    assert logout_res.status_code == 200
    assert client.get("/api/admin/analysis").status_code == 401


def test_admin_analysis_bifurcation_and_averages(client: TestClient) -> None:
    # Submit two positive and one negative feedback entries
    entries = [
        {
            "participant_name": "Priya",
            "topics_covered": "covered",  # 5.0
            "resource_person_rating": 5,
            "theory_and_hands_on": 5,
            "exam_supportive": 5,
            "further_training_needed": "no",
        },  # score = 5.00 -> positive
        {
            "participant_name": "Rohan",
            "topics_covered": "covered",  # 5.0
            "resource_person_rating": 4,
            "theory_and_hands_on": 4,
            "exam_supportive": 3,
            "further_training_needed": "yes",
            "further_training_topic": "SQLite optimization",
        },  # score = 4.00 -> positive
        {
            "participant_name": "Kiran",
            "topics_covered": "not_covered",  # 1.0
            "resource_person_rating": 2,
            "theory_and_hands_on": 2,
            "exam_supportive": 1,
            "further_training_needed": "maybe",
            "further_training_topic": "REST security",
        },  # score = 1.50 -> negative
    ]
    for entry in entries:
        assert client.post("/api/feedback", json=entry).status_code == 201

    login_res = client.post(
        "/admin/login",
        data={"username": "admin", "password": "secret-password"},
        follow_redirects=False,
    )
    assert login_res.status_code == 303

    analysis_res = client.get("/api/admin/analysis")
    assert analysis_res.status_code == 200
    summary = analysis_res.json()

    assert summary["total_feedback"] == 3
    assert summary["positive_count"] == 2
    assert summary["negative_count"] == 1
    assert summary["positive_percentage"] == 66.7
    assert summary["negative_percentage"] == 33.3
    # Average of (5.00 + 4.00 + 1.50) / 3 = 3.50
    assert summary["average_overall_score"] == 3.5
    assert summary["average_resource_person_rating"] == 3.67
    assert summary["average_theory_and_hands_on"] == 3.67
    assert summary["average_exam_supportive"] == 3.0
    assert summary["topics_covered_count"] == 2
    assert summary["topics_not_covered_count"] == 1
    assert summary["further_training_counts"] == {"yes": 1, "maybe": 1, "no": 1}
    assert set(summary["requested_topics"]) == {"SQLite optimization", "REST security"}
    assert len(summary["feedback_items"]) == 3

    # Filtered views
    pos_only = client.get("/api/admin/analysis?sentiment=positive").json()
    assert len(pos_only["feedback_items"]) == 2
    assert all(item["sentiment"] == "positive" for item in pos_only["feedback_items"])

    neg_only = client.get("/api/admin/analysis?sentiment=negative").json()
    assert len(neg_only["feedback_items"]) == 1
    assert neg_only["feedback_items"][0]["participant_name"] == "Kiran"
    assert neg_only["feedback_items"][0]["sentiment"] == "negative"

    # Dashboard HTML reflects computed metrics
    dash_html = client.get("/admin/dashboard?tab=analysis").text
    assert "3.50 / 5.00" in dash_html
    assert "66.7%" in dash_html
    assert "33.3%" in dash_html
