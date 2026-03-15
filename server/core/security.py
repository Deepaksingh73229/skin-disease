"""
app/core/security.py

JWT utility functions used across the app.
Uses python-jose for signing/verifying tokens.

Install:  uv add python-jose[cryptography]
"""

import os
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from fastapi import HTTPException, status

# ---------------------------------------------------------------------------
# Config — set these in your .env
# ---------------------------------------------------------------------------

SECRET_KEY       = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
ALGORITHM        = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7))  # 7 days


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """
    Sign a JWT with the given payload.

    Args:
        data:          Arbitrary dict — must include "sub" (subject / user id).
        expires_delta: Override the default expiry window.

    Returns:
        Signed JWT string.
    """
    payload = data.copy()
    expire  = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# ---------------------------------------------------------------------------
# Decode / verify
# ---------------------------------------------------------------------------

def decode_access_token(token: str) -> dict:
    """
    Verify and decode a JWT.

    Raises:
        HTTPException(401) if the token is invalid or expired.

    Returns:
        The decoded payload dict.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("sub") is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token missing subject claim.",
            )
        return payload
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {exc}",
        )


# ---------------------------------------------------------------------------
# FastAPI dependency — use in protected routes
# ---------------------------------------------------------------------------

from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

_bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = _bearer_scheme,  # type: ignore[assignment]
) -> dict:
    """
    FastAPI dependency that extracts and validates the JWT from the
    Authorization: Bearer <token> header.

    Usage:
        @router.get("/me")
        def me(current_user: dict = Depends(get_current_user)):
            return {"userId": current_user["sub"], "role": current_user["role"]}
    """
    return decode_access_token(credentials.credentials)