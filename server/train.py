import tensorflow as tf
from tensorflow.keras import layers, models
import os

# Training data configuration:
TRAINING_DATASET_PATH = "datasets/train"
TESTING_DATASET_PATH = "datasets/test"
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

class_names = trainingData.class_names
print(f"Detected Classes:\n {class_names}")

# Loading training data:
validationData = tf.keras.utils.image_dataset_from_directory(
  TRAINING_DATASET_PATH,
  validation_split=0.2,
  subset="validation",
  seed=123,
  image_size=(IMG_HEIGHT, IMG_WIDTH),
  batch_size=BATCH_SIZE
)

class_names1 = trainingData.class_names
print(f"Training Classes:\n {class_names1}")

# Loading validation data:
testingData = tf.keras.utils.image_dataset_from_directory(
  TESTING_DATASET_PATH,
  seed=123,
  image_size=(IMG_HEIGHT, IMG_WIDTH),
  batch_size=BATCH_SIZE
)

# Build the CNN architecture
num_classes = len(trainingData.class_names)

data_augmentation = tf.keras.Sequential([
  layers.RandomFlip("horizontal"),
  layers.RandomRotation(0.1),
  layers.RandomZoom(0.1),
])

model = models.Sequential([
  layers.Rescaling(1./255, input_shape=(IMG_HEIGHT, IMG_WIDTH, 3)),
  data_augmentation,

  layers.Conv2D(32, 3, activation='relu'),
  layers.MaxPooling2D(),

  layers.Conv2D(64, 3, activation='relu'),
  layers.MaxPooling2D(),

  layers.Conv2D(128, 3, activation='relu'),
  layers.MaxPooling2D(),

  layers.GlobalAveragePooling2D(),

  layers.Dense(128, activation='relu'),
  layers.Dropout(0.5),

  layers.Dense(num_classes, activation='softmax')
])

# model = models.Sequential([
#   layers.Rescaling(1./255, input_shape=(IMG_HEIGHT, IMG_WIDTH, 3)),
#   layers.Conv2D(32, 3, activation='relu'),
#   layers.MaxPooling2D(),
#   layers.Conv2D(64, 3, activation='relu'),
#   layers.MaxPooling2D(),
#   layers.Flatten(),
#   layers.Dense(128, activation='relu'),
#   layers.Dense(num_classes)
# ])

# Compile the model
# model.compile(
#   optimizer='adam',
#   loss=tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
#   metrics=['accuracy']
# )

model.compile(
  optimizer='adam',
  loss='sparse_categorical_crossentropy',
  metrics=['accuracy']
)

# At the end of train.py
model.fit(trainingData, validation_data=validationData, epochs=10)

# Save as a standard Keras file
model.save("skin_disease_model.keras")
print("Model training complete and saved as skin_disease_model.keras")