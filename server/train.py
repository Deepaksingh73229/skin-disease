import tensorflow as tf
from tensorflow.keras import layers, models
import os

# Training data configuration:
TRAINING_DATASET_PATH = "datasets/SkinDisease/train"
TESTING_DATASET_PATH = "datasets/SkinDisease/test"
IMG_HEIGHT = 180
IMG_WIDTH = 180
BATCH_SIZE = 32
EPOCHS = 10  # Number of times the model sees the entire dataset

# Loading training data:
trainingData = tf.keras.utils.image_dataset_from_directory(
    TRAINING_DATASET_PATH,
    validation_split=0.2,
    subset="training",
    seed=123,
    image_size=(IMG_HEIGHT, IMG_WIDTH),
    batch_size=BATCH_SIZE
)

# Loading training data:
validationData = tf.keras.utils.image_dataset_from_directory(
    TRAINING_DATASET_PATH,
    validation_split=0.2,
    subset="training",
    seed=123,
    image_size=(IMG_HEIGHT, IMG_WIDTH),
    batch_size=BATCH_SIZE
)

# Loading validation data:
testingData = tf.keras.utils.image_dataset_from_directory(
    TESTING_DATASET_PATH,
    seed=123,
    image_size=(IMG_HEIGHT, IMG_WIDTH),
    batch_size=BATCH_SIZE
)

class_names = trainingData.class_names
print(f"Detected Classes:\n {class_names}")

class_names1 = trainingData.class_names
print(f"Training Classes:\n {class_names1}")