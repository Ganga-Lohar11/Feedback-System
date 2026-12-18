"""Business logic: password hashing, feedback scoring, and analysis."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Literal

from app.schemas import (
    FURTHER_TRAINING_LABELS,
    TOPICS_COVERED_LABELS,
    FeedbackAnalysisSummary,
    FeedbackCreate,
    FeedbackRecord,
    FurtherTrainingOption,
    TopicsCoveredOption,
)

POSITIVE_THRESHOLD = 3.5


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt_hex = salt or secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_hex.encode("utf-8"),
        120_000,
    ).hex()
    return f"{salt_hex}${derived}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored salt$hash string."""
    if "$" not in stored_hash:
        return False
    salt_hex, _ = stored_hash.split("$", 1)
    candidate = hash_password(password, salt=salt_hex)
    return hmac.compare_digest(candidate, stored_hash)


def compute_score_and_sentiment(
    payload: FeedbackCreate,
) -> tuple[float, Literal["positive", "negative"]]:
    """Compute normalized 1-5 overall score from Q1-Q4 and classify sentiment.

    Q1 ('covered' -> 5.0, 'not_covered' -> 1.0) and Q2-Q4 (1-5 scales) are averaged.
    Submissions scoring >= 3.5 are classified as 'positive'; below 3.5 as 'negative'.
    """
    q1_score = 5.0 if payload.topics_covered == TopicsCoveredOption.COVERED else 1.0
    total = (
        q1_score
        + float(payload.resource_person_rating)
        + float(payload.theory_and_hands_on)
        + float(payload.exam_supportive)
    )
    overall_score = round(total / 4.0, 2)
    sentiment: Literal["positive", "negative"] = (
        "positive" if overall_score >= POSITIVE_THRESHOLD else "negative"
    )
    return overall_score, sentiment


def build_feedback_record(row: dict) -> FeedbackRecord:
    """Convert a SQLite row dict into a decorated FeedbackRecord."""
    topics_val = row["topics_covered"]
    training_val = row["further_training_needed"]
    return FeedbackRecord(
        id=row["id"],
        participant_name=row["participant_name"],
        topics_covered=topics_val,
        topics_covered_label=TOPICS_COVERED_LABELS.get(topics_val, topics_val),
        resource_person_rating=row["resource_person_rating"],
        theory_and_hands_on=row["theory_and_hands_on"],
        exam_supportive=row["exam_supportive"],
        further_training_needed=training_val,
        further_training_label=FURTHER_TRAINING_LABELS.get(training_val, training_val),
        further_training_topic=row["further_training_topic"],
        comments=row["comments"],
        overall_score=row["overall_score"],
        sentiment=row["sentiment"],
        created_at=row["created_at"],
    )


def analyze_feedback(
    records: list[FeedbackRecord],
    sentiment_filter: str | None = None,
) -> FeedbackAnalysisSummary:
    """Bifurcate feedback into positive/negative and compute overall & per-question averages."""
    total = len(records)
    positive_count = sum(1 for item in records if item.sentiment == "positive")
    negative_count = total - positive_count

    if total == 0:
        filtered_items: list[FeedbackRecord] = []
        return FeedbackAnalysisSummary(
            total_feedback=0,
            positive_count=0,
            negative_count=0,
            positive_percentage=0.0,
            negative_percentage=0.0,
            average_overall_score=0.0,
            average_resource_person_rating=0.0,
            average_theory_and_hands_on=0.0,
            average_exam_supportive=0.0,
            topics_covered_count=0,
            topics_not_covered_count=0,
            topics_covered_percentage=0.0,
            further_training_counts={
                FurtherTrainingOption.YES.value: 0,
                FurtherTrainingOption.MAYBE.value: 0,
                FurtherTrainingOption.NO.value: 0,
            },
            requested_topics=[],
            feedback_items=filtered_items,
        )

    topics_covered_count = sum(
        1 for item in records if item.topics_covered == TopicsCoveredOption.COVERED.value
    )
    topics_not_covered_count = total - topics_covered_count

    training_counts = {
        FurtherTrainingOption.YES.value: 0,
        FurtherTrainingOption.MAYBE.value: 0,
        FurtherTrainingOption.NO.value: 0,
    }
    requested_topics: list[str] = []
    for item in records:
        if item.further_training_needed in training_counts:
            training_counts[item.further_training_needed] += 1
        if item.further_training_topic and item.further_training_topic not in requested_topics:
            requested_topics.append(item.further_training_topic)

    if sentiment_filter in ("positive", "negative"):
        filtered_items = [item for item in records if item.sentiment == sentiment_filter]
    else:
        filtered_items = records

    return FeedbackAnalysisSummary(
        total_feedback=total,
        positive_count=positive_count,
        negative_count=negative_count,
        positive_percentage=round((positive_count / total) * 100, 1),
        negative_percentage=round((negative_count / total) * 100, 1),
        average_overall_score=round(sum(item.overall_score for item in records) / total, 2),
        average_resource_person_rating=round(
            sum(item.resource_person_rating for item in records) / total, 2
        ),
        average_theory_and_hands_on=round(
            sum(item.theory_and_hands_on for item in records) / total, 2
        ),
        average_exam_supportive=round(sum(item.exam_supportive for item in records) / total, 2),
        topics_covered_count=topics_covered_count,
        topics_not_covered_count=topics_not_covered_count,
        topics_covered_percentage=round((topics_covered_count / total) * 100, 1),
        further_training_counts=training_counts,
        requested_topics=requested_topics,
        feedback_items=filtered_items,
    )
