"""Pydantic schemas and question option definitions for the Feedback System."""

from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class TopicsCoveredOption(str, Enum):
    """Q1 options: whether the topics are covered as per the plan."""

    NOT_COVERED = "not_covered"
    COVERED = "covered"


class FurtherTrainingOption(str, Enum):
    """Q5 options: whether further training on a specific topic is needed."""

    NO = "no"
    MAYBE = "maybe"
    YES = "yes"


LIKERT_LABELS: dict[int, str] = {
    1: "Strongly Disagree",
    2: "Disagree",
    3: "Neutral",
    4: "Agree",
    5: "Strongly Agree",
}

RESOURCE_RATING_LABELS: dict[int, str] = {
    1: "1 - Poor",
    2: "2 - Fair",
    3: "3 - Good",
    4: "4 - Very Good",
    5: "5 - Excellent",
}

TOPICS_COVERED_LABELS: dict[str, str] = {
    TopicsCoveredOption.NOT_COVERED.value: "a. Not covered",
    TopicsCoveredOption.COVERED.value: "b. Covered",
}

FURTHER_TRAINING_LABELS: dict[str, str] = {
    FurtherTrainingOption.NO.value: "No, current coverage is sufficient",
    FurtherTrainingOption.MAYBE.value: "Maybe / Optional",
    FurtherTrainingOption.YES.value: "Yes, further training is needed",
}


class FeedbackCreate(BaseModel):
    """Payload submitted by a participant on the single-page feedback form."""

    participant_name: Optional[str] = Field(default="Anonymous", max_length=120)
    topics_covered: TopicsCoveredOption
    resource_person_rating: int = Field(..., ge=1, le=5)
    theory_and_hands_on: int = Field(..., ge=1, le=5)
    exam_supportive: int = Field(..., ge=1, le=5)
    further_training_needed: FurtherTrainingOption
    further_training_topic: Optional[str] = Field(default="", max_length=250)
    comments: Optional[str] = Field(default="", max_length=1000)

    @field_validator("participant_name", mode="before")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> str:
        """Default blank participant names to Anonymous."""
        if value is None or not str(value).strip():
            return "Anonymous"
        return str(value).strip()

    @field_validator("further_training_topic", "comments", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: Optional[str]) -> str:
        """Trim optional text inputs safely."""
        if value is None:
            return ""
        return str(value).strip()


class FeedbackRecord(BaseModel):
    """Persisted feedback response enriched with score and sentiment."""

    id: int
    participant_name: str
    topics_covered: str
    topics_covered_label: str
    resource_person_rating: int
    theory_and_hands_on: int
    exam_supportive: int
    further_training_needed: str
    further_training_label: str
    further_training_topic: str
    comments: str
    overall_score: float
    sentiment: Literal["positive", "negative"]
    created_at: str


class AdminLoginRequest(BaseModel):
    """Admin credentials payload for login API."""

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class FeedbackAnalysisSummary(BaseModel):
    """Aggregated analytics for the Admin Dashboard."""

    total_feedback: int
    positive_count: int
    negative_count: int
    positive_percentage: float
    negative_percentage: float
    average_overall_score: float
    average_resource_person_rating: float
    average_theory_and_hands_on: float
    average_exam_supportive: float
    topics_covered_count: int
    topics_not_covered_count: int
    topics_covered_percentage: float
    further_training_counts: dict[str, int]
    requested_topics: list[str]
    feedback_items: list[FeedbackRecord]
