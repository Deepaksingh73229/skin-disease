import os
import math
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models, callbacks, mixed_precision

# ──────────────────────────────────────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Configuration  (edit here — nothing else needs changing)
# ──────────────────────────────────────────────────────────────────────────────
@dataclass
class Config:
    # Paths
    train_dir:   str = "datasets/train"
    test_dir:    str = "datasets/test"
    output_dir:  str = "outputs"

    # Progressive image sizes: start small, end at full resolution
    img_sizes:   list = field(default_factory=lambda: [128, 224, 300])

    # Final (canonical) size used at inference
    img_height:  int = 300
    img_width:   int = 300

    # Batch sizes per stage (reduce if OOM; increase if RAM allows)
    batch_sizes: list = field(default_factory=lambda: [32, 24, 16])

    # Epochs per progressive stage + fine-tune
    epochs_per_stage: list = field(default_factory=lambda: [8, 8, 10])
    epochs_fine_tune: int  = 20

    # Optimiser
    lr_head:     float = 3e-4
    lr_fine:     float = 5e-6
    weight_decay: float = 1e-4

    # Fine-tune: number of backbone layers to unfreeze (from the end)
    unfreeze_last_n: int = 60

    # Regularisation
    label_smoothing: float = 0.1
    dropout_1:       float = 0.4
    dropout_2:       float = 0.25

    # Mixed precision: "mixed_float16" | "mixed_bfloat16" | "float32"
    # bfloat16 is safer on CPU / older GPUs; float16 fastest on modern GPUs
    precision:   str = "mixed_bfloat16"

    # Reproducibility
    seed:        int = 42

    # Validation split
    val_split:   float = 0.2


CFG = Config()

# ──────────────────────────────────────────────────────────────────────────────
# Setup
# ──────────────────────────────────────────────────────────────────────────────

def setup(cfg: Config) -> None:
    tf.random.set_seed(cfg.seed)
    np.random.seed(cfg.seed)

    # Mixed precision
    mixed_precision.set_global_policy(cfg.precision)
    log.info("Mixed precision policy: %s", cfg.precision)

    # Limit GPU memory growth (prevents OOM crashes)
    for gpu in tf.config.list_physical_devices("GPU"):
        tf.config.experimental.set_memory_growth(gpu, True)
        log.info("GPU memory growth enabled: %s", gpu)

    # Use only 1 inter-op thread per physical core on CPU (reduces context switching)
    cpu_count = os.cpu_count() or 2
    tf.config.threading.set_inter_op_parallelism_threads(max(1, cpu_count // 2))
    tf.config.threading.set_intra_op_parallelism_threads(cpu_count)

    Path(cfg.output_dir).mkdir(parents=True, exist_ok=True)
    log.info("Output directory: %s", cfg.output_dir)


# ──────────────────────────────────────────────────────────────────────────────
# Data pipeline
# ──────────────────────────────────────────────────────────────────────────────

def build_augmentation(img_size: int) -> tf.keras.Sequential:
    """Light augmentation for small sizes, heavier for full resolution."""
    base = [
        layers.RandomFlip("horizontal"),
        layers.RandomRotation(0.1),
        layers.RandomZoom(0.1),
    ]
    if img_size >= 224:
        base += [
            layers.RandomContrast(0.15),
            layers.RandomBrightness(0.1),
            # CutMix / MixUp omitted for simplicity; add via tf.data if desired
        ]
    return tf.keras.Sequential(base, name="augmentation")


def load_datasets(
    cfg: Config,
    img_size: int,
    batch_size: int,
    num_classes: int,
) -> tuple[tf.data.Dataset, tf.data.Dataset, tf.data.Dataset]:
    AUTOTUNE = tf.data.AUTOTUNE

    def one_hot(img, lbl):
        return img, tf.one_hot(lbl, depth=num_classes)

    train_ds = tf.keras.utils.image_dataset_from_directory(
        cfg.train_dir,
        validation_split=cfg.val_split,
        subset="training",
        seed=cfg.seed,
        image_size=(img_size, img_size),
        batch_size=batch_size,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        cfg.train_dir,
        validation_split=cfg.val_split,
        subset="validation",
        seed=cfg.seed,
        image_size=(img_size, img_size),
        batch_size=batch_size,
    )
    test_ds = tf.keras.utils.image_dataset_from_directory(
        cfg.test_dir,
        image_size=(img_size, img_size),
        batch_size=batch_size,
    )

    train_ds = (
        train_ds
        .map(one_hot, num_parallel_calls=AUTOTUNE)
        .cache()                  # cache decoded images in RAM
        .shuffle(2048, seed=cfg.seed)
        .prefetch(AUTOTUNE)
    )
    val_ds = (
        val_ds
        .map(one_hot, num_parallel_calls=AUTOTUNE)
        .cache()
        .prefetch(AUTOTUNE)
    )
    test_ds = (
        test_ds
        .map(one_hot, num_parallel_calls=AUTOTUNE)
        .prefetch(AUTOTUNE)
    )

    return train_ds, val_ds, test_ds


def compute_class_weights(train_dir: str, class_names: list) -> dict:
    """Balanced class weighting without loading images — just count files."""
    counts = np.array([
        len(list(Path(train_dir, cls).glob("*")))
        for cls in class_names
    ], dtype=float)
    total = counts.sum()
    n = len(class_names)
    weights = {i: total / (n * c) for i, c in enumerate(counts)}
    log.info("Class weights (min=%.3f, max=%.3f)", min(weights.values()), max(weights.values()))
    return weights


def get_class_names(train_dir: str) -> list:
    return sorted([
        d.name for d in Path(train_dir).iterdir() if d.is_dir()
    ])


# ──────────────────────────────────────────────────────────────────────────────
# Model
# ──────────────────────────────────────────────────────────────────────────────

def build_model(cfg: Config, num_classes: int, img_size: int) -> tf.keras.Model:
    """
    EfficientNetV2-S backbone.
    • Smaller than B3 but outperforms it on most benchmarks.
    • Includes built-in preprocessing — no separate preprocess_input needed.
    """
    base = tf.keras.applications.EfficientNetV2S(
        input_shape=(img_size, img_size, 3),
        include_top=False,
        weights="imagenet",
        include_preprocessing=True,   # handles [0,255] → normalised internally
    )
    base.trainable = False

    augmentation = build_augmentation(img_size)

    inputs = layers.Input(shape=(img_size, img_size, 3), name="input_image")
    x = augmentation(inputs)
    x = base(x, training=False)

    # Head
    x = layers.GlobalAveragePooling2D(name="gap")(x)
    x = layers.BatchNormalization(name="head_bn")(x)
    x = layers.Dense(512, activation="swish", name="dense_1",
                     kernel_regularizer=tf.keras.regularizers.l2(cfg.weight_decay))(x)
    x = layers.Dropout(cfg.dropout_1, name="drop_1")(x)
    x = layers.Dense(128, activation="swish", name="dense_2",
                     kernel_regularizer=tf.keras.regularizers.l2(cfg.weight_decay))(x)
    x = layers.Dropout(cfg.dropout_2, name="drop_2")(x)

    # dtype=float32 for the final layer — required when using mixed precision
    outputs = layers.Dense(
        num_classes, activation="softmax", name="predictions", dtype="float32"
    )(x)

    return models.Model(inputs, outputs, name="skin_disease_classifier")


def resize_model(model: tf.keras.Model, cfg: Config, num_classes: int, new_size: int) -> tf.keras.Model:
    """Rebuild model at a new resolution, copying head weights."""
    new_model = build_model(cfg, num_classes, new_size)
    # Transfer head weights by layer name
    for layer in model.layers:
        try:
            new_model.get_layer(layer.name).set_weights(layer.get_weights())
        except (ValueError, AttributeError):
            pass
    return new_model


# ──────────────────────────────────────────────────────────────────────────────
# Callbacks
# ──────────────────────────────────────────────────────────────────────────────

def make_callbacks(cfg: Config, tag: str) -> list:
    out = Path(cfg.output_dir)
    return [
        callbacks.ModelCheckpoint(
            filepath=str(out / "best_model.keras"),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1,
        ),
        callbacks.EarlyStopping(
            monitor="val_loss",
            patience=6,
            restore_best_weights=True,
            verbose=1,
        ),
        callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=3,
            min_lr=1e-7,
            verbose=1,
        ),
        callbacks.TensorBoard(
            log_dir=str(out / "logs" / tag),
            histogram_freq=0,   # set to 1 for weight histograms (slower)
        ),
        callbacks.CSVLogger(str(out / f"history_{tag}.csv")),
        callbacks.TerminateOnNaN(),
    ]


# ──────────────────────────────────────────────────────────────────────────────
# Cosine-decay schedule with warm-up (more stable than flat lr)
# ──────────────────────────────────────────────────────────────────────────────

class WarmUpCosineDecay(tf.keras.optimizers.schedules.LearningRateSchedule):
    def __init__(self, base_lr: float, total_steps: int, warmup_steps: int = 0):
        super().__init__()
        self.base_lr = base_lr
        self.total_steps = total_steps
        self.warmup_steps = warmup_steps

    def __call__(self, step):
        step = tf.cast(step, tf.float32)
        warmup = tf.cast(self.warmup_steps, tf.float32)
        total  = tf.cast(self.total_steps, tf.float32)

        def during_warmup():
            return self.base_lr * (step / tf.maximum(warmup, 1.0))

        def after_warmup():
            progress = (step - warmup) / tf.maximum(total - warmup, 1.0)
            cosine   = 0.5 * (1.0 + tf.cos(math.pi * progress))
            return self.base_lr * cosine

        return tf.cond(step < warmup, during_warmup, after_warmup)

    def get_config(self):
        return {
            "base_lr":      self.base_lr,
            "total_steps":  self.total_steps,
            "warmup_steps": self.warmup_steps,
        }


# ──────────────────────────────────────────────────────────────────────────────
# Training phases
# ──────────────────────────────────────────────────────────────────────────────

def train_head(
    model: tf.keras.Model,
    train_ds: tf.data.Dataset,
    val_ds:   tf.data.Dataset,
    class_weight: dict,
    cfg:      Config,
    epochs:   int,
    tag:      str,
) -> tf.keras.callbacks.History:
    steps = len(train_ds) * epochs
    warmup = len(train_ds) * 2

    schedule = WarmUpCosineDecay(cfg.lr_head, steps, warmup)
    optimizer = tf.keras.optimizers.AdamW(
        learning_rate=schedule,
        weight_decay=cfg.weight_decay,
        clipnorm=1.0,
    )

    model.compile(
        optimizer=optimizer,
        loss=tf.keras.losses.CategoricalCrossentropy(
            label_smoothing=cfg.label_smoothing
        ),
        metrics=["accuracy", tf.keras.metrics.AUC(name="auc")],
    )

    log.info("── Phase: head training [%s] ──", tag)
    return model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        class_weight=class_weight,
        callbacks=make_callbacks(cfg, tag),
    )


def fine_tune(
    model:        tf.keras.Model,
    train_ds:     tf.data.Dataset,
    val_ds:       tf.data.Dataset,
    class_weight: dict,
    cfg:          Config,
) -> tf.keras.callbacks.History:
    # Unfreeze last N layers of the backbone
    backbone = model.get_layer("efficientnetv2-s")
    backbone.trainable = True
    for layer in backbone.layers[: -cfg.unfreeze_last_n]:
        layer.trainable = False

    trainable = sum(w.numpy().size for w in model.trainable_weights)
    log.info("Fine-tune: %d trainable parameters", trainable)

    steps  = len(train_ds) * cfg.epochs_fine_tune
    warmup = len(train_ds) * 1

    schedule = WarmUpCosineDecay(cfg.lr_fine, steps, warmup)
    optimizer = tf.keras.optimizers.AdamW(
        learning_rate=schedule,
        weight_decay=cfg.weight_decay,
        clipnorm=0.5,   # tighter clipping for fine-tune
    )

    # No label smoothing during fine-tune — let the model commit
    model.compile(
        optimizer=optimizer,
        loss=tf.keras.losses.CategoricalCrossentropy(),
        metrics=["accuracy", tf.keras.metrics.AUC(name="auc")],
    )

    log.info("── Phase: fine-tuning backbone ──")
    return model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=cfg.epochs_fine_tune,
        class_weight=class_weight,
        callbacks=make_callbacks(cfg, "fine_tune"),
    )


# ──────────────────────────────────────────────────────────────────────────────
# Evaluation + Export
# ──────────────────────────────────────────────────────────────────────────────

def evaluate_and_save(
    model:     tf.keras.Model,
    test_ds:   tf.data.Dataset,
    cfg:       Config,
    class_names: list,
) -> None:
    loss, acc, auc = model.evaluate(test_ds, verbose=1)
    log.info("Test  accuracy : %.4f", acc)
    log.info("Test  AUC      : %.4f", auc)
    log.info("Test  loss     : %.4f", loss)

    out = Path(cfg.output_dir)

    # Save full model (float32 weights for safe deployment)
    model.save(out / "skin_disease_model_final.keras")
    log.info("Model saved → %s", out / "skin_disease_model_final.keras")

    # Save class-name mapping
    (out / "class_names.txt").write_text("\n".join(class_names))
    log.info("Class names saved → %s", out / "class_names.txt")

    # Optional: export to TF-Lite for edge deployment
    try:
        converter = tf.lite.TFLiteConverter.from_keras_model(model)
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        tflite_model = converter.convert()
        (out / "skin_disease_model.tflite").write_bytes(tflite_model)
        log.info("TFLite model saved → %s", out / "skin_disease_model.tflite")
    except Exception as e:
        log.warning("TFLite export failed (non-critical): %s", e)


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main():
    cfg = CFG
    setup(cfg)

    class_names = get_class_names(cfg.train_dir)
    num_classes = len(class_names)
    log.info("Classes (%d): %s", num_classes, class_names)

    class_weight = compute_class_weights(cfg.train_dir, class_names)

    # ── Progressive training ────────────────────────────────────────────────
    model: Optional[tf.keras.Model] = None

    for stage_idx, (img_size, batch_size, epochs) in enumerate(
        zip(cfg.img_sizes, cfg.batch_sizes, cfg.epochs_per_stage)
    ):
        log.info("═══ Stage %d/%d  img=%d  bs=%d  epochs=%d ═══",
                 stage_idx + 1, len(cfg.img_sizes), img_size, batch_size, epochs)

        train_ds, val_ds, _ = load_datasets(cfg, img_size, batch_size, num_classes)

        if model is None:
            model = build_model(cfg, num_classes, img_size)
        else:
            model = resize_model(model, cfg, num_classes, img_size)

        log.info("Total params: {:,}".format(model.count_params()))

        train_head(
            model, train_ds, val_ds, class_weight, cfg,
            epochs=epochs, tag=f"stage_{stage_idx + 1}_size{img_size}",
        )

    # ── Fine-tune at full resolution ────────────────────────────────────────
    log.info("═══ Fine-tune  img=%d ═══", cfg.img_height)
    train_ds, val_ds, test_ds = load_datasets(
        cfg, cfg.img_height, cfg.batch_sizes[-1], num_classes
    )

    fine_tune(model, train_ds, val_ds, class_weight, cfg)

    # ── Evaluate & export ───────────────────────────────────────────────────
    evaluate_and_save(model, test_ds, cfg, class_names)


if __name__ == "__main__":
    main()