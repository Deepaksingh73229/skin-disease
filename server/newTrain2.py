import tensorflow as tf
from tensorflow.keras import layers, models
import numpy as np

# ==============================
# Configuration
# ==============================
TRAINING_DATASET_PATH = "datasets/train"
TESTING_DATASET_PATH = "datasets/test"

IMG_HEIGHT = 300
IMG_WIDTH = 300
BATCH_SIZE = 16

EPOCHS_INITIAL = 15
EPOCHS_FINE_TUNE = 30

# ==============================
# Load Dataset
# ==============================
train_ds = tf.keras.utils.image_dataset_from_directory(
    TRAINING_DATASET_PATH,
    validation_split=0.2,
    subset="training",
    seed=123,
    image_size=(IMG_HEIGHT, IMG_WIDTH),
    batch_size=BATCH_SIZE
)

val_ds = tf.keras.utils.image_dataset_from_directory(
    TRAINING_DATASET_PATH,
    validation_split=0.2,
    subset="validation",
    seed=123,
    image_size=(IMG_HEIGHT, IMG_WIDTH),
    batch_size=BATCH_SIZE
)

test_ds = tf.keras.utils.image_dataset_from_directory(
    TESTING_DATASET_PATH,
    image_size=(IMG_HEIGHT, IMG_WIDTH),
    batch_size=BATCH_SIZE
)

class_names = train_ds.class_names
num_classes = len(class_names)

print("Total Classes:", num_classes)

# ==============================
# Compute Class Weights
# ==============================
label_counts = np.zeros(num_classes)
for _, labels in train_ds:
    for label in labels.numpy():
        label_counts[label] += 1

total = label_counts.sum()
class_weight = {i: total / (num_classes * count) for i, count in enumerate(label_counts)}
print("Class weights:", class_weight)

# ==============================
# One-Hot Encoding (Fixes label_smoothing issue)
# ==============================
def one_hot_encode(image, label):
    return image, tf.one_hot(label, depth=num_classes)

train_ds = train_ds.map(one_hot_encode)
val_ds = val_ds.map(one_hot_encode)
test_ds = test_ds.map(one_hot_encode)

# ==============================
# Optimize Data Pipeline
# ==============================
AUTOTUNE = tf.data.AUTOTUNE
train_ds = train_ds.shuffle(1000).prefetch(AUTOTUNE)
val_ds = val_ds.prefetch(AUTOTUNE)
test_ds = test_ds.prefetch(AUTOTUNE)

# ==============================
# Data Augmentation
# ==============================
data_augmentation = tf.keras.Sequential([
    layers.RandomFlip("horizontal_and_vertical"),
    layers.RandomRotation(0.15),
    layers.RandomZoom(0.15),
    layers.RandomContrast(0.15),
])

# ==============================
# Load EfficientNetB3 Backbone
# ==============================
base_model = tf.keras.applications.EfficientNetB3(
    input_shape=(IMG_HEIGHT, IMG_WIDTH, 3),
    include_top=False,
    weights="imagenet"
)

base_model.trainable = False

# ==============================
# Build Model
# ==============================
inputs = layers.Input(shape=(IMG_HEIGHT, IMG_WIDTH, 3))

# EfficientNet preprocessing
x = tf.keras.applications.efficientnet.preprocess_input(inputs)

x = data_augmentation(x)
x = base_model(x, training=False)

x = layers.GlobalAveragePooling2D()(x)
x = layers.BatchNormalization()(x)

x = layers.Dense(512, activation='swish')(x)
x = layers.Dropout(0.4)(x)

x = layers.Dense(128, activation='swish')(x)
x = layers.Dropout(0.3)(x)

outputs = layers.Dense(num_classes, activation='softmax')(x)

model = models.Model(inputs, outputs)

# ==============================
# Compile Phase 1
# ==============================
model.compile(
    optimizer=tf.keras.optimizers.Adam(1e-3),
    loss=tf.keras.losses.CategoricalCrossentropy(label_smoothing=0.1),
    metrics=['accuracy']
)

early_stop = tf.keras.callbacks.EarlyStopping(
    monitor="val_loss",
    patience=6,
    restore_best_weights=True
)

checkpoint = tf.keras.callbacks.ModelCheckpoint(
    "best_model.keras",
    monitor="val_accuracy",
    save_best_only=True
)

print("\nTraining Head...\n")

model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS_INITIAL,
    class_weight=class_weight,
    callbacks=[early_stop, checkpoint]
)

# ==============================
# Fine-Tuning
# ==============================
base_model.trainable = True

# Freeze early layers
for layer in base_model.layers[:-40]:
    layer.trainable = False

model.compile(
    optimizer=tf.keras.optimizers.Adam(1e-5),
    loss=tf.keras.losses.CategoricalCrossentropy(),
    metrics=['accuracy']
)

print("\nFine-Tuning Backbone...\n")

model.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS_FINE_TUNE,
    class_weight=class_weight,
    callbacks=[early_stop, checkpoint]
)

# ==============================
# Evaluate
# ==============================
test_loss, test_accuracy = model.evaluate(test_ds)

print("\nFinal Test Accuracy:", test_accuracy)
print("Final Test Loss:", test_loss)

model.save("skin_disease_model_optimized_final.keras")

print("\nModel saved successfully.")