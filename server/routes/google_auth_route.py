import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from pydantic import BaseModel, EmailStr, Field

from core.security import create_access_token
from core.database import get_db
from models.user_schema import (
    AuthProvider, UserCreate, UserInDB, UserResponse, UserRole,
    USERS_COLLECTION,
)
from models.profile_schema import (
    ProfileCreate, ProfileInDB,
    PROFILES_COLLECTION,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")


# ---------------------------------------------------------------------------
# Request / Response shapes
# ---------------------------------------------------------------------------

class GoogleAuthRequest(BaseModel):
    email:      EmailStr
    first_name: str       = Field(..., alias="firstName", min_length=1, max_length=64)
    last_name:  str | None = Field(default=None, alias="lastName", max_length=64)
    image:      str | None = None

    model_config = {"populate_by_name": True}


class GoogleAuthResponse(BaseModel):
    access_token: str  = Field(..., alias="accessToken")
    user_id:      str  = Field(..., alias="userId")
    role:         str
    is_new:       bool = Field(..., alias="isNew")

    model_config = {"populate_by_name": True, "use_enum_values": True}


# ---------------------------------------------------------------------------
# Helper: verify Google id_token and return the verified payload
# ---------------------------------------------------------------------------

def verify_google_token(raw_token: str) -> dict:
    """
    Raises HTTPException(401) if the token is invalid, expired, or
    issued for a different client_id.
    """
    try:
        payload = google_id_token.verify_oauth2_token(
            raw_token,
            google_requests.Request(),
            GOOGLE_CLIENT_ID,
        )
        return payload
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid Google token: {exc}",
        )


# ---------------------------------------------------------------------------
# Helper: extract Bearer token from Authorization header
# ---------------------------------------------------------------------------

def extract_bearer(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization header.",
        )
    return auth_header.removeprefix("Bearer ").strip()


# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------

@router.post(
    "/google",
    response_model=GoogleAuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Google OAuth sign-in / register",
)
async def google_auth(
    body:    GoogleAuthRequest,
    request: Request,
    db=Depends(get_db),
):
    # ── 1. Verify the Google id_token ──────────────────────────────────────
    raw_token     = extract_bearer(request)
    google_payload = verify_google_token(raw_token)

    # Cross-check: email in body must match the verified token
    if google_payload.get("email") != body.email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email mismatch between token and request body.",
        )

    # ── 2. Look up the user in MongoDB ─────────────────────────────────────
    existing_user = await db[USERS_COLLECTION].find_one({"email": body.email})

    # ── 3a. New user — create user + profile ──────────────────────────────
    if existing_user is None:
        # Build and insert user document
        user_in = UserCreate(
            firstName=body.first_name,
            lastName=body.last_name,
            email=body.email,
            image=body.image,
            role=UserRole.PATIENT,
            auth_provider=AuthProvider.GOOGLE,
        )
        user_doc = UserInDB(**user_in.model_dump(by_alias=True)).to_mongo()
        user_result = await db[USERS_COLLECTION].insert_one(user_doc)
        user_id     = user_result.inserted_id

        # Build and insert an empty profile linked to the new user
        profile_in  = ProfileCreate(userId=str(user_id))
        profile_doc = ProfileInDB(**profile_in.model_dump(by_alias=True)).to_mongo()
        await db[PROFILES_COLLECTION].insert_one(profile_doc)

        role   = UserRole.PATIENT.value
        is_new = True

    # ── 3b. Existing user — update lastLoginAt ────────────────────────────
    else:
        user_id = existing_user["_id"]
        role    = existing_user.get("role", UserRole.PATIENT.value)
        is_new  = False

        await db[USERS_COLLECTION].update_one(
            {"_id": user_id},
            {
                "$set": {
                    "lastLoginAt": datetime.now(timezone.utc).replace(tzinfo=None),
                    "updatedAt":   datetime.now(timezone.utc).replace(tzinfo=None),
                    # Keep image in sync with Google profile in case it changed
                    **({"image": body.image} if body.image else {}),
                }
            },
        )

    # ── 4. Issue your own access token ─────────────────────────────────────
    access_token = create_access_token(
        data={"sub": str(user_id), "role": role}
    )

    return GoogleAuthResponse(
        accessToken=access_token,
        userId=str(user_id),
        role=role,
        isNew=is_new,
    )