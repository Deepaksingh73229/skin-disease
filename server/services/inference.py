"""
services/inference.py
═════════════════════
Inference service for the EfficientNetV2-S skin-disease classifier
trained with train_optimized.py.

Key design decisions
────────────────────
• Model is loaded once at FastAPI lifespan startup via load_model().
• EfficientNetV2-S was trained with include_preprocessing=True, so raw
  [0, 255] uint8 pixels are passed directly — NO manual normalisation.
• Input size is 300 × 300 (matches training Config.img_height/width).
• Class names are loaded from the outputs/class_names.txt file written
  by the trainer, so they always stay in sync with the saved model.
• predict() is a pure function: bytes-in, InferenceResult-out.
"""

import io
import logging
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image, UnidentifiedImageError

logger = logging.getLogger(__name__)

# ── Paths (override via environment variables) ────────────────────────────────

MODEL_PATH       = Path(os.getenv("MODEL_PATH",       "outputs/best_model.keras"))
CLASS_NAMES_PATH = Path(os.getenv("CLASS_NAMES_PATH", "outputs/class_names.txt"))

# ── Inference config ──────────────────────────────────────────────────────────

# Must match Config.img_height / img_width in train_optimized.py
IMG_HEIGHT = 300
IMG_WIDTH  = 300

# How many top predictions to return as "alternatives"
TOP_K = 3

# Suppress alternatives below this confidence threshold (percentage)
MIN_CONFIDENCE_PCT = 10.0


# ── Class names ───────────────────────────────────────────────────────────────

def _load_class_names() -> list[str]:
    """
    Load class names from the text file written by the trainer.
    Falls back to a hardcoded list if the file is missing, so the
    service still starts during local development without a trained model.
    """
    if CLASS_NAMES_PATH.exists():
        names = [
            line.strip()
            for line in CLASS_NAMES_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        logger.info("Loaded %d class names from %s", len(names), CLASS_NAMES_PATH)
        return names

    # ── Fallback (update if your dataset changes) ─────────────────────────
    logger.warning(
        "class_names.txt not found at '%s'. Using hardcoded fallback list.",
        CLASS_NAMES_PATH,
    )
    return [
        "Acne",
        "Actinic_Keratosis",
        "Benign_tumors",
        "Bullous",
        "Candidiasis",
        "DrugEruption",
        "Eczema",
        "Infestations_Bites",
        "Lichen",
        "Lupus",
        "Moles",
        "Psoriasis",
        "Rosacea",
        "Seborrh_Keratoses",
        "SkinCancer",
        "Sun_Sunlight_Damage",
        "Tinea",
        "Vascular_Tumors",
        "Vasculitis",
        "vitiligo",
        "Warts",
    ]


CLASS_NAMES: list[str] = _load_class_names()


# ── Model singleton ───────────────────────────────────────────────────────────

_model = None


def load_model():
    """
    Load the Keras model into memory exactly once.

    Call this during FastAPI lifespan startup so the first request
    does not bear the cold-start penalty.

    Raises:
        FileNotFoundError: if the .keras file does not exist.
    """
    global _model
    if _model is not None:
        return _model

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model not found at '{MODEL_PATH}'. "
            "Run the training script first, or set MODEL_PATH env var."
        )

    import tensorflow as tf  # deferred import — keeps startup fast if TF unused

    logger.info("Loading model from %s …", MODEL_PATH)
    _model = tf.keras.models.load_model(str(MODEL_PATH))
    logger.info(
        "Model loaded. Input shape: %s | Output classes: %d",
        _model.input_shape,
        _model.output_shape[-1],
    )

    # Sanity check: output dimension must match class list length
    num_model_classes = _model.output_shape[-1]
    if num_model_classes != len(CLASS_NAMES):
        logger.warning(
            "Model output dim (%d) ≠ CLASS_NAMES length (%d). "
            "Predictions will use index-based fallback names.",
            num_model_classes,
            len(CLASS_NAMES),
        )

    return _model


# ── Result types ──────────────────────────────────────────────────────────────

class Prediction(NamedTuple):
    condition:  str
    confidence: float  # percentage, 0–100, rounded to 2 dp


class InferenceResult(NamedTuple):
    top_prediction: Prediction
    alternatives:   list[Prediction]   # top-K minus the best, above MIN_CONFIDENCE_PCT
    raw_scores:     dict[str, float]   # all class probabilities as percentages


# ── Preprocessing ─────────────────────────────────────────────────────────────

def _preprocess(image_bytes: bytes) -> np.ndarray:
    """
    Decode image bytes and prepare a batch tensor for EfficientNetV2-S.

    The model was trained with include_preprocessing=True, meaning it
    applies its own internal normalisation on [0, 255] uint8 input.
    DO NOT apply any external normalisation (e.g. mobilenet_v2.preprocess_input
    or manual /255.0 scaling) — this would corrupt the pixel distribution.

    Returns:
        np.ndarray of shape (1, 300, 300, 3), dtype float32, values in [0, 255].

    Raises:
        ValueError: if the bytes cannot be decoded as an image.
    """
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except UnidentifiedImageError as exc:
        raise ValueError(f"Cannot decode image bytes: {exc}") from exc
    except Exception as exc:
        raise ValueError(f"Unexpected error opening image: {exc}") from exc

    img = img.resize((IMG_WIDTH, IMG_HEIGHT), Image.LANCZOS)

    arr = np.array(img, dtype=np.float32)   # (300, 300, 3)  — raw [0, 255]
    arr = np.expand_dims(arr, axis=0)       # (1, 300, 300, 3)
    return arr


# ── Main inference function ───────────────────────────────────────────────────

def predict(image_bytes: bytes) -> InferenceResult:
    """
    Run skin-disease inference on raw image bytes.

    Args:
        image_bytes: Raw bytes from an uploaded image file.

    Returns:
        InferenceResult containing the top prediction, alternatives, and
        the full raw-score dictionary.

    Raises:
        ValueError:   Image cannot be decoded or is invalid.
        RuntimeError: Model is not loaded (call load_model() first).
    """
    model = load_model()

    tensor = _preprocess(image_bytes)  # ValueError propagates to caller

    # model.predict → shape (1, num_classes); verbose=0 suppresses progress bar
    probs: np.ndarray = model.predict(tensor, verbose=0)[0]  # (num_classes,)

    num_classes = len(probs)

    # Use model-output-length as the authoritative class count
    names = (
        CLASS_NAMES
        if len(CLASS_NAMES) == num_classes
        else [f"class_{i}" for i in range(num_classes)]
    )

    # Build full score map (percentage, 2 dp)
    raw_scores: dict[str, float] = {
        names[i]: round(float(probs[i]) * 100, 2)
        for i in range(num_classes)
    }

    # Sort descending by confidence
    ranked = sorted(raw_scores.items(), key=lambda x: x[1], reverse=True)

    top = Prediction(condition=ranked[0][0], confidence=ranked[0][1])

    alternatives = [
        Prediction(condition=name, confidence=conf)
        for name, conf in ranked[1:TOP_K]
        if conf >= MIN_CONFIDENCE_PCT
    ]

    return InferenceResult(
        top_prediction=top,
        alternatives=alternatives,
        raw_scores=raw_scores,
    )