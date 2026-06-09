"""
routes/predict_route.py
═══════════════════════
POST /api/v1/predict  — skin disease classification from an uploaded image.
"""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from services.inference import InferenceResult, load_model, predict

router = APIRouter(prefix="/api/v1", tags=["prediction"])

# ── Constants ─────────────────────────────────────────────────────────────────

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
MAX_FILE_BYTES     = 20 * 1024 * 1024  # 20 MB

# Confidence thresholds for the human-readable message
_HIGH_CONF   = 80.0
_MEDIUM_CONF = 50.0


# ── Response schemas ──────────────────────────────────────────────────────────

class PredictionItem(BaseModel):
    condition:  str
    confidence: float  # percentage 0–100


class PredictResponse(BaseModel):
    top_prediction: PredictionItem
    alternatives:   list[PredictionItem]
    raw_scores:     dict[str, float]
    message:        str


# ── Model readiness dependency ────────────────────────────────────────────────

def model_ready():
    """
    FastAPI dependency that ensures the Keras model is loaded before the
    route handler runs. If load_model() raises (e.g. model file missing),
    the caller receives a 503 instead of a cryptic 500.
    """
    try:
        load_model()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Prediction service not ready: {exc}",
        )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _confidence_message(confidence: float) -> str:
    if confidence >= _HIGH_CONF:
        return "High confidence detection. Please consult a dermatologist to confirm."
    if confidence >= _MEDIUM_CONF:
        return "Moderate confidence. The result may not be definitive — see a specialist."
    return "Low confidence. Image quality may be insufficient or the condition is unclear."


# ── Route ─────────────────────────────────────────────────────────────────────

@router.post(
    "/predict",
    response_model=PredictResponse,
    summary="Skin disease prediction from image",
    description=(
        "Upload a skin image (JPEG / PNG / WEBP / BMP, max 20 MB). "
        "Returns the top predicted condition, confidence score, up to "
        "two alternative diagnoses, and full raw class probabilities."
    ),
    dependencies=[Depends(model_ready)],
)
async def predict_skin_disease(
    file: UploadFile = File(..., description="Skin image — JPEG, PNG, WEBP, or BMP"),
) -> PredictResponse:

    # ── 1. Validate MIME type ─────────────────────────────────────────────
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Unsupported file type '{file.content_type}'. "
                "Accepted types: JPEG, PNG, WEBP, BMP."
            ),
        )

    # ── 2. Read & size-check ──────────────────────────────────────────────
    image_bytes = await file.read()

    if len(image_bytes) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds the 20 MB limit.",
        )

    if len(image_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    # ── 3. Run inference ──────────────────────────────────────────────────
    try:
        result: InferenceResult = predict(image_bytes)
    except ValueError as exc:
        # Image could not be decoded / is corrupt
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference failed: {exc}",
        )

    # ── 4. Build and return response ──────────────────────────────────────
    return PredictResponse(
        top_prediction=PredictionItem(
            condition=result.top_prediction.condition,
            confidence=result.top_prediction.confidence,
        ),
        alternatives=[
            PredictionItem(condition=p.condition, confidence=p.confidence)
            for p in result.alternatives
        ],
        raw_scores=result.raw_scores,
        message=_confidence_message(result.top_prediction.confidence),
    )