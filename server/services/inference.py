import os
import io
import logging
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

# ── config ────────────────────────────────────────────────────────────────────

MODEL_PATH  = Path(os.getenv("MODEL_PATH", "models/skin_disease_model2.keras"))
IMG_HEIGHT  = 224   # MobileNetV2 expects 224×224 — NOT 300
IMG_WIDTH   = 224
TOP_K       = 3          # return top-3 predictions
MIN_CONFIDENCE = 0.10    # suppress predictions below 10%

# ── class names ───────────────────────────────────────────────────────────────
# These MUST match the folder names in your datasets/train directory,
# in the exact alphabetical order TensorFlow assigned them during training.
# Run `python -c "import tensorflow as tf; ds = tf.keras.utils.image_dataset_from_directory('datasets/train'); print(ds.class_names)"` to verify.

CLASS_NAMES = [
    # "Acne",
    # "Atopic Dermatitis",
    # "Eczema",
    # "Melanoma",
    # "Psoriasis",
    # "Rosacea",
    # ← add / reorder to match your actual training class_names list

    'Acne', 
    'Actinic_Keratosis', 
    'Benign_tumors', 
    'Bullous', 
    'Candidiasis', 
    'DrugEruption', 
    'Eczema', 
    'Infestations_Bites', 
    'Lichen', 
    'Lupus', 
    'Moles', 
    'Psoriasis', 
    'Rosacea', 
    'Seborrh_Keratoses', 
    'SkinCancer', 
    'Sun_Sunlight_Damage', 
    'Tinea', 
    'Unknown_Normal', 
    'Vascular_Tumors', 
    'Vasculitis', 
    'vitiligo', 
    'Warts'
]

# ── model singleton ───────────────────────────────────────────────────────────

_model = None   # loaded once on first call


def load_model():
    """
    Load the Keras model into memory.
    Called once during FastAPI lifespan startup so the first
    API request is not slow.
    """
    global _model
    if _model is not None:
        return _model

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model not found at '{MODEL_PATH}'. "
            "Set the MODEL_PATH environment variable or place the .keras file there."
        )

    # Import TensorFlow here so the startup penalty is isolated
    import tensorflow as tf
    logger.info(f"Loading model from {MODEL_PATH} …")
    _model = tf.keras.models.load_model(str(MODEL_PATH))
    logger.info("✅ Model loaded successfully.")
    return _model


# ── result type ───────────────────────────────────────────────────────────────

class Prediction(NamedTuple):
    condition:  str
    confidence: float   # 0–100


class InferenceResult(NamedTuple):
    top_prediction: Prediction
    alternatives:   list[Prediction]   # other top-K results
    raw_scores:     dict[str, float]   # all class probabilities


# ── preprocessing ─────────────────────────────────────────────────────────────

def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """
    Convert raw image bytes → numpy array ready for model.predict().

    Steps:
      1. Decode bytes → PIL Image
      2. Convert to RGB  (handles PNG with alpha, grayscale, etc.)
      3. Resize to 224×224 (MobileNetV2 input size)
      4. Convert to float32 array  shape: (224, 224, 3)
      5. Add batch dimension       shape: (1, 224, 224, 3)
      6. Apply MobileNetV2 normalisation (scales pixels to [-1, 1])
    """
    import tensorflow as tf

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize((IMG_WIDTH, IMG_HEIGHT), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)           # (224, 224, 3)
    arr = np.expand_dims(arr, axis=0)               # (1, 224, 224, 3)
    arr = tf.keras.applications.mobilenet_v2.preprocess_input(arr)  # scales to [-1, 1]
    return arr


# ── main inference function ───────────────────────────────────────────────────

def predict(image_bytes: bytes) -> InferenceResult:
    """
    Run inference on raw image bytes.

    Args:
        image_bytes: Raw bytes from an uploaded image file.

    Returns:
        InferenceResult with top prediction, alternatives, and all raw scores.

    Raises:
        ValueError: If the image cannot be decoded.
        RuntimeError: If the model is not loaded.
    """
    model = load_model()

    try:
        tensor = preprocess_image(image_bytes)
    except Exception as exc:
        raise ValueError(f"Could not decode image: {exc}") from exc

    # model.predict returns shape (1, num_classes)
    probs = model.predict(tensor, verbose=0)[0]   # shape: (num_classes,)

    # Build full score map
    raw_scores = {
        CLASS_NAMES[i]: round(float(probs[i]) * 100, 2)
        for i in range(len(CLASS_NAMES))
    }

    # Sort by confidence descending
    ranked = sorted(raw_scores.items(), key=lambda x: x[1], reverse=True)

    top = Prediction(condition=ranked[0][0], confidence=ranked[0][1])

    alternatives = [
        Prediction(condition=name, confidence=conf)
        for name, conf in ranked[1:TOP_K]
        if conf >= MIN_CONFIDENCE * 100
    ]

    return InferenceResult(
        top_prediction=top,
        alternatives=alternatives,
        raw_scores=raw_scores,
    )