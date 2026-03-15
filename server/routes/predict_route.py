from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from services.inference import predict, InferenceResult

router = APIRouter(prefix="/api/v1", tags=["prediction"])

# ── allowed MIME types ────────────────────────────────────────────────────────
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
MAX_FILE_SIZE  = 20 * 1024 * 1024   # 20 MB


# ── response schema ───────────────────────────────────────────────────────────

class PredictionItem(BaseModel):
    condition:  str
    confidence: float   # percentage 0–100


class PredictResponse(BaseModel):
    top_prediction: PredictionItem
    alternatives:   list[PredictionItem]
    raw_scores:     dict[str, float]
    message:        str


# ── route ─────────────────────────────────────────────────────────────────────

@router.post(
    "/predict",
    response_model=PredictResponse,
    summary="Skin disease prediction from image",
)
async def predict_skin_disease(
    file: UploadFile = File(..., description="Skin image (JPG / PNG / WEBP)")
):
    # ── 1. Validate file type ─────────────────────────────────────────────
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{file.content_type}'. Use JPEG, PNG, or WEBP.",
        )

    # ── 2. Read bytes ─────────────────────────────────────────────────────
    image_bytes = await file.read()

    if len(image_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds 20 MB limit.",
        )

    # ── 3. Run inference ──────────────────────────────────────────────────
    try:
        result: InferenceResult = predict(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Inference failed: {exc}")

    # ── 4. Build response ─────────────────────────────────────────────────
    confidence = result.top_prediction.confidence
    if confidence >= 80:
        message = "High confidence detection. Please consult a dermatologist to confirm."
    elif confidence >= 50:
        message = "Moderate confidence. The result may not be definitive — see a specialist."
    else:
        message = "Low confidence. Image quality may be insufficient or condition is unclear."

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
        message=message,
    )