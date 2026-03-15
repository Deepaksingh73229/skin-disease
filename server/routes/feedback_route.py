"""
routes/feedback_route.py

POST /api/v1/feedback
  Create a feedback record for a skin disease prediction.

  - Authenticated users:   feedback is linked to their userId.
  - Unauthenticated users: feedback is stored anonymously (userId = null).
    The endpoint intentionally does NOT require auth so frictionless
    feedback is always possible. Abuse protection is handled via
    rate-limiting middleware (e.g. slowapi) configured in main.py.

GET /api/v1/feedback/me
  Return all feedback submitted by the currently authenticated user,
  newest first (requires valid Bearer token).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from core.database import get_db
from core.security import decode_access_token        # returns {"sub": user_id, "role": ...} or None
from models.feedback_schema import (
    FEEDBACKS_COLLECTION,
    FeedbackCreate,
    FeedbackInDB,
    FeedbackResponse,
)

print("Feedback API")

router = APIRouter(prefix="/api/v1/feedback", tags=["feedback"], redirect_slashes=False)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _optional_user_id(request: Request) -> str | None:
    """
    Extract user_id from Bearer token if present; return None otherwise.
    Never raises — authentication is optional for this endpoint.
    """
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth.removeprefix("Bearer ").strip()
    try:
        payload = decode_access_token(token)
        return payload.get("sub") if payload else None
    except Exception:
        return None


def _require_user_id(request: Request) -> str:
    """
    Strictly require a valid Bearer token.
    Raises HTTP 401 if missing or invalid.
    """
    user_id = _optional_user_id(request)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return user_id


# ─────────────────────────────────────────────────────────────────────────────
# Startup: ensure indexes exist
# Called from main.py lifespan or startup event.
# ─────────────────────────────────────────────────────────────────────────────

async def ensure_feedback_indexes(db) -> None:
    """
    Create MongoDB indexes for the feedbacks collection.
    Safe to call multiple times — motor ignores already-existing indexes.
    """
    col = db[FEEDBACKS_COLLECTION]
    await col.create_index("userId")                               # 1. by user
    await col.create_index("condition")                            # 2. by disease
    await col.create_index("createdAt")                            # 3. time range
    await col.create_index(                                        # 4. vote stats
        [("condition", 1), ("accuracyVote", 1)],
        name="condition_vote_compound",
    )


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/v1/feedback
# ─────────────────────────────────────────────────────────────────────────────

@router.post(
    "",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit feedback on a skin disease prediction",
    description=(
        "Stores user feedback (accuracy vote, star rating, optional comment) "
        "for a predicted skin condition.\n\n"
        "Authentication is **optional**. Authenticated requests link feedback "
        "to the user's account; unauthenticated requests are stored anonymously.\n\n"
        "At least one of `accuracyVote` or `rating` must be provided."
    ),
)
async def create_feedback(
    body:    FeedbackCreate,
    request: Request,
    db=Depends(get_db),
):
    # ── 1. Resolve caller identity (optional) ─────────────────────────────
    user_id = _optional_user_id(request)

    # ── 2. Build document ─────────────────────────────────────────────────
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    doc_in = FeedbackInDB(
        userId=user_id,
        condition=body.condition,
        accuracyVote=body.accuracy_vote,
        rating=body.rating,
        comment=body.comment,
        confidence=body.confidence,
        createdAt=now,
    )

    # ── 3. Insert into MongoDB ────────────────────────────────────────────
    try:
        result = await db[FEEDBACKS_COLLECTION].insert_one(doc_in.to_mongo())
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save feedback: {exc}",
        )

    # ── 4. Return confirmation ────────────────────────────────────────────
    return FeedbackResponse(
        feedbackId=str(result.inserted_id),
        condition=body.condition,
        accuracyVote=body.accuracy_vote.value if body.accuracy_vote else None,
        rating=body.rating,
        createdAt=now,
    )


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/v1/feedback/me
# ─────────────────────────────────────────────────────────────────────────────

class FeedbackItem(BaseModel):
    """Single feedback record returned inside the list response."""
    feedback_id:   str            = Field(..., alias="feedbackId")
    condition:     str
    accuracy_vote: str | None     = Field(default=None, alias="accuracyVote")
    rating:        int | None     = None
    comment:       str | None     = None
    confidence:    float | None   = None
    created_at:    datetime       = Field(..., alias="createdAt")

    model_config = {"populate_by_name": True}


class MyFeedbackResponse(BaseModel):
    total:     int
    feedbacks: list[FeedbackItem]


@router.get(
    "/me",
    response_model=MyFeedbackResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all feedback submitted by the authenticated user",
)
async def get_my_feedback(
    request: Request,
    db=Depends(get_db),
    skip:  int = 0,
    limit: int = 20,
):
    # ── 1. Require authentication ─────────────────────────────────────────
    user_id = _require_user_id(request)

    # ── 2. Query ──────────────────────────────────────────────────────────
    col    = db[FEEDBACKS_COLLECTION]
    cursor = col.find({"userId": user_id}).sort("createdAt", -1).skip(skip).limit(limit)
    docs   = await cursor.to_list(length=limit)
    total  = await col.count_documents({"userId": user_id})

    # ── 3. Serialise ──────────────────────────────────────────────────────
    items = [
        FeedbackItem(
            feedbackId   = str(doc["_id"]),
            condition    = doc["condition"],
            accuracyVote = doc.get("accuracyVote"),
            rating       = doc.get("rating"),
            comment      = doc.get("comment"),
            confidence   = doc.get("confidence"),
            createdAt    = doc["createdAt"],
        )
        for doc in docs
    ]

    return MyFeedbackResponse(total=total, feedbacks=items)