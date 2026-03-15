from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from bson import ObjectId
from pydantic import BaseModel, Field, field_validator, model_validator


# ── Collection name constant ───────────────────────────────────────────────
FEEDBACKS_COLLECTION = "feedbacks"


# ── Enums ──────────────────────────────────────────────────────────────────
class AccuracyVote(str, Enum):
    CORRECT   = "correct"
    INCORRECT = "incorrect"


# ── ObjectId serialiser ────────────────────────────────────────────────────

class PyObjectId(str):
    """Pydantic-compatible wrapper around bson.ObjectId."""

    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v: Any) -> str:
        if isinstance(v, ObjectId):
            return str(v)
        if isinstance(v, str) and ObjectId.is_valid(v):
            return v
        raise ValueError(f"Invalid ObjectId: {v!r}")

    @classmethod
    def __get_pydantic_core_schema__(cls, _source_type, _handler):
        from pydantic_core import core_schema
        return core_schema.no_info_plain_validator_function(cls.validate)


# ─────────────────────────────────────────────────────────────────────────────
# Request body — what the client POSTs
# ─────────────────────────────────────────────────────────────────────────────

class FeedbackCreate(BaseModel):
    """
    Validated input accepted by POST /api/v1/feedback.
    userId is injected server-side from the JWT; it is NOT in the request body.
    """
    condition:     str            = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Predicted skin disease label from /predict.",
    )
    accuracy_vote: AccuracyVote | None = Field(
        default=None,
        alias="accuracyVote",
        description="User's verdict on whether the prediction was correct.",
    )
    rating:        int | None     = Field(
        default=None,
        ge=1,
        le=5,
        description="Overall star rating (1 = poor, 5 = excellent).",
    )
    comment:       str | None     = Field(
        default=None,
        max_length=500,
        description="Optional free-text feedback (max 500 characters).",
    )
    confidence:    float | None   = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Model confidence percentage at the time of feedback.",
    )

    model_config = {"populate_by_name": True}

    # ── At least one signal must be provided ──────────────────────────────
    @model_validator(mode="after")
    def at_least_one_field(self) -> "FeedbackCreate":
        if self.accuracy_vote is None and self.rating is None:
            raise ValueError(
                "Feedback must include at least an accuracy_vote or a rating."
            )
        return self

    # ── Sanitise comment ──────────────────────────────────────────────────
    @field_validator("comment", mode="before")
    @classmethod
    def strip_comment(cls, v: str | None) -> str | None:
        if v is None:
            return None
        stripped = v.strip()
        return stripped if stripped else None


# ─────────────────────────────────────────────────────────────────────────────
# Database document — the shape stored in MongoDB
# ─────────────────────────────────────────────────────────────────────────────

class FeedbackInDB(BaseModel):
    """
    Full document as it lives in the 'feedbacks' collection.
    Built by the route handler from FeedbackCreate + JWT userId.
    """
    id:            PyObjectId | None = Field(default=None, alias="_id")
    user_id:       str | None        = Field(default=None,  alias="userId")
    condition:     str               = Field(...)
    accuracy_vote: AccuracyVote | None = Field(default=None, alias="accuracyVote")
    rating:        int | None        = Field(default=None)
    comment:       str | None        = Field(default=None)
    confidence:    float | None      = Field(default=None)
    created_at:    datetime          = Field(
        default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        alias="createdAt",
    )

    model_config = {"populate_by_name": True, "use_enum_values": True}

    def to_mongo(self) -> dict:
        """Serialise to a plain dict suitable for motor / pymongo insert."""
        data = self.model_dump(
            by_alias=True,
            exclude_none=True,
            exclude={"_id"},          # let MongoDB generate _id on insert
        )
        # Convert enum to its string value (use_enum_values handles this,
        # but be explicit for clarity)
        if isinstance(data.get("accuracyVote"), AccuracyVote):
            data["accuracyVote"] = data["accuracyVote"].value
        return data


# ─────────────────────────────────────────────────────────────────────────────
# API response — what the endpoint returns to the client
# ─────────────────────────────────────────────────────────────────────────────

class FeedbackResponse(BaseModel):
    """Slim response returned to the caller after a successful insert."""
    feedback_id:   str            = Field(..., alias="feedbackId")
    condition:     str
    accuracy_vote: str | None     = Field(default=None, alias="accuracyVote")
    rating:        int | None     = None
    created_at:    datetime       = Field(..., alias="createdAt")

    model_config = {"populate_by_name": True}